package main

import (
	"bufio"
	"bytes"
	"context"
	"encoding/binary"
	"errors"
	"fmt"
	"io"
	"os"
	"os/exec"
	"path/filepath"
	"regexp"
	"runtime"
	"strings"
	"time"
)

// A separately built restore executable enables the fixed USB operations.
var enableUSB = "0"

const (
	otaName         = "mico_all_616cd9d93_1.62.2.bin"
	updateSHA256    = "2ee4a5c87acbf8a2a2c96b4ca25a40fba105ade4752ef112682f63ecb1947277"
	bootPartition   = 0x600000
	systemPartition = 0x2800000
	dtbReadSize     = 0x40000
)

type stockPayloads struct {
	boot, system, dtb []byte
}

func loadPayloads(file string) (stockPayloads, error) {
	input, err := os.Open(file)
	if err != nil {
		return stockPayloads{}, err
	}
	defer input.Close()
	data, err := readStock(input)
	if err != nil {
		return stockPayloads{}, err
	}
	if _, err := inspectContainer(data); err != nil {
		return stockPayloads{}, err
	}
	part := func(index int) []byte {
		at := int(binary.LittleEndian.Uint32(data[16+index*4:]))
		n := int(binary.LittleEndian.Uint32(data[at+8:]))
		return data[at+segmentHead : at+segmentHead+n]
	}
	return stockPayloads{boot: part(2), system: part(1), dtb: part(5)}, nil
}

type recoveryDevice interface {
	requireBoot0() error
	readPartition(part string, size int, path string) error
	writeSystem0(path string) error
}

func matchesPartition(path string, size int, prefix []byte) (bool, error) {
	file, err := os.Open(path)
	if err != nil {
		return false, err
	}
	defer file.Close()
	info, err := file.Stat()
	if err != nil {
		return false, err
	}
	if !info.Mode().IsRegular() || info.Size() != int64(size) || len(prefix) == 0 || len(prefix) > size {
		return false, fmt.Errorf("读回文件长度不正确，要求 %d 字节", size)
	}
	block := make([]byte, 64*1024)
	for len(prefix) > 0 {
		n := min(len(prefix), len(block))
		if _, err := io.ReadFull(file, block[:n]); err != nil {
			return false, err
		}
		if !bytes.Equal(block[:n], prefix[:n]) {
			return false, nil
		}
		prefix = prefix[n:]
	}
	return true, nil
}

func performRecovery(dev recoveryDevice, stock stockPayloads, scratch string, write bool, progress io.Writer) error {
	if err := dev.requireBoot0(); err != nil {
		return err
	}
	verify := func(part string, size int, known []byte) error {
		path := filepath.Join(scratch, part+".read")
		defer os.Remove(path)
		fmt.Fprintf(progress, "核对 %s…\n", part)
		if err := dev.readPartition(part, size, path); err != nil {
			return fmt.Errorf("%s 读回失败: %w", part, err)
		}
		ok, err := matchesPartition(path, size, known)
		if err != nil {
			return fmt.Errorf("%s 读回无效: %w", part, err)
		}
		if !ok {
			return fmt.Errorf("%s 与 OH2P 1.62.2 原厂基线不一致", part)
		}
		return nil
	}
	for _, part := range []string{"boot0", "boot1"} {
		if err := verify(part, bootPartition, stock.boot); err != nil {
			return err
		}
	}
	if err := verify("dtb", dtbReadSize, stock.dtb); err != nil {
		if alternate := verify("_aml_dtb", dtbReadSize, stock.dtb); alternate != nil {
			return fmt.Errorf("无法确认原厂 DTB (%v; %v)", err, alternate)
		}
	}
	if err := verify("system1", systemPartition, stock.system); err != nil {
		return fmt.Errorf("无法确认原厂回退槽: %w", err)
	}
	fmt.Fprintln(progress, "原厂启动基线及回退槽字节已核对。读取 system0…")
	old := filepath.Join(scratch, "system0.before")
	defer os.Remove(old)
	if err := dev.readPartition("system0", systemPartition, old); err != nil {
		return err
	}
	alreadyStock, err := matchesPartition(old, systemPartition, stock.system)
	if err != nil {
		return err
	}
	if alreadyStock {
		fmt.Fprintln(progress, "system0 已是校验通过的原厂系统，无需写入。")
		return nil
	}
	if !write {
		fmt.Fprintln(progress, "只读检查通过，system0 可进入恢复流程。")
		return nil
	}

	image := filepath.Join(scratch, "root.squashfs")
	defer os.Remove(image)
	if err := os.WriteFile(image, stock.system, 0o600); err != nil {
		return err
	}
	if err := dev.requireBoot0(); err != nil {
		return err
	}
	fmt.Fprintln(progress, "开始恢复 system0。请保持供电和 USB 连接。")
	if err := dev.writeSystem0(image); err != nil {
		return fmt.Errorf("写入未确认，工具已停止，请勿当作恢复成功: %w", err)
	}
	if err := verify("system0", systemPartition, stock.system); err != nil {
		return fmt.Errorf("写后校验未通过，工具已停止，请勿当作恢复成功: %w", err)
	}
	fmt.Fprintln(progress, "原厂 system0 写入和读回校验通过。请拔掉 USB 数据线后重新给音箱上电。")
	return nil
}

type usbDevice struct {
	update, instance string
}

var (
	failedUSB = regexp.MustCompile(`(?im)^(?:\s*err\s*:|\s*(?:can not|cannot) find device|[^\r\n]*\bfailed\s*[.!]?\s*$)`)
	bootLine  = regexp.MustCompile(`(?m)^[ \t]*boot_part[ \t]*=[ \t]*(\S+)[ \t\r]*$`)
)

func (dev usbDevice) execute(timeout time.Duration, args ...string) (string, error) {
	ctx, cancel := context.WithTimeout(context.Background(), timeout)
	defer cancel()
	command := exec.CommandContext(ctx, dev.update, args...)
	command.Dir = filepath.Dir(dev.update)
	output, err := command.CombinedOutput()
	if ctx.Err() != nil {
		return "", fmt.Errorf("USB 操作超时: %w", ctx.Err())
	}
	if err != nil || failedUSB.Match(output) {
		tail := strings.TrimSpace(string(output))
		if len(tail) > 600 {
			tail = tail[len(tail)-600:]
		}
		return "", fmt.Errorf("USB 操作未通过 (%v): %s", err, tail)
	}
	return string(output), nil
}

func connectedInstance() (string, error) {
	ctx, cancel := context.WithTimeout(context.Background(), 12*time.Second)
	defer cancel()
	powershell := filepath.Join(os.Getenv("SystemRoot"), "System32", "WindowsPowerShell", "v1.0", "powershell.exe")
	output, err := exec.CommandContext(ctx, powershell, "-NoProfile", "-NonInteractive", "-Command",
		`$ErrorActionPreference='Stop'; Get-PnpDevice -PresentOnly | Where-Object {$_.InstanceId -match '^USB\\VID_1B8E&PID_(C003|0CEE)(?:&[^\\]+)?\\'} | ForEach-Object {$_.InstanceId}`).Output()
	if err != nil {
		return "", fmt.Errorf("Windows 无法枚举晶晨 USB 设备: %w", err)
	}
	instances := strings.Fields(string(output))
	if len(instances) != 1 {
		return "", fmt.Errorf("要求只连接一台处于晶晨刷机模式的设备，发现 %d 台", len(instances))
	}
	return instances[0], nil
}

func (dev usbDevice) ensureSame() error {
	instance, err := connectedInstance()
	if err != nil {
		return err
	}
	if !strings.EqualFold(instance, dev.instance) {
		return errors.New("USB 设备连接发生变化")
	}
	return nil
}

func (dev usbDevice) requireBoot0() error {
	if err := dev.ensureSame(); err != nil {
		return err
	}
	output, err := dev.execute(8*time.Second, "bulkcmd", "printenv boot_part")
	if err != nil {
		return err
	}
	if !reportsBoot0(output) {
		return errors.New("未读到明确的 boot_part=boot0，停止恢复")
	}
	return nil
}

func reportsBoot0(output string) bool {
	lines := bootLine.FindAllStringSubmatch(output, 2)
	return len(lines) == 1 && lines[0][1] == "boot0"
}

func (dev usbDevice) readPartition(part string, size int, path string) error {
	if err := dev.ensureSame(); err != nil {
		return err
	}
	_, err := dev.execute(4*time.Minute, "mread", "store", part, "normal", fmt.Sprintf("0x%x", size), path)
	return err
}

func (dev usbDevice) writeSystem0(path string) error {
	if err := dev.ensureSame(); err != nil {
		return err
	}
	_, err := dev.execute(6*time.Minute, "partition", "system0", path)
	return err
}

func officialRestore(write bool) error {
	if runtime.GOOS != "windows" || enableUSB != "1" {
		return errors.New("本程序仅支持本地固件文件预检")
	}
	exe, err := os.Executable()
	if err != nil {
		return err
	}
	root := filepath.Dir(exe)
	stock, err := loadPayloads(filepath.Join(root, "firmware", otaName))
	if err != nil {
		return err
	}
	dev := usbDevice{update: filepath.Join(root, "flash-tool", "bin", "update.exe")}
	binary, err := os.ReadFile(dev.update)
	if err != nil || digest(binary) != updateSHA256 {
		return errors.New("刷机程序缺失或校验不匹配")
	}
	fmt.Println("OH2P 官方 1.62.2 恢复工程版。仅恢复 system0。")
	if write {
		fmt.Print("确认只有一台目标音箱已连接。输入 RESTORE 后进入恢复流程: ")
		answer, _ := bufio.NewReader(os.Stdin).ReadString('\n')
		if strings.TrimSpace(answer) != "RESTORE" {
			return errors.New("已取消，未写入设备")
		}
	}
	fmt.Println("正在等待晶晨 USB 握手。请按说明让音箱进入刷机模式。")
	deadline := time.Now().Add(90 * time.Second)
	for {
		output, err := dev.execute(3*time.Second, "identify")
		if err == nil && strings.Contains(strings.ToLower(output), "firmware version") {
			break
		}
		if time.Now().After(deadline) {
			return errors.New("未捕获到 USB 握手，未写入设备")
		}
		time.Sleep(300 * time.Millisecond)
	}
	dev.instance, err = connectedInstance()
	if err != nil {
		return err
	}
	scratch, err := os.MkdirTemp("", "oh2p-stock-restore-")
	if err != nil {
		return err
	}
	defer os.Remove(scratch)
	return performRecovery(dev, stock, scratch, write, os.Stdout)
}
