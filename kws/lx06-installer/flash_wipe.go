package main

import (
	"fmt"
	"os"
	"path/filepath"
	"strings"
)

// The USB utility can exit zero even when U-Boot rejected a command. A process
// exit code alone does not confirm an erase; require the device status ACK.
type wipeCommandStatus struct {
	Confirmed bool
	Failed    bool
}

func (s *wipeCommandStatus) Consume(line string) {
	text := strings.ToLower(strings.TrimSpace(line))
	if text == "read status return success" {
		s.Confirmed = true
		return
	}
	if usbReportedError(text) || strings.Contains(strings.ReplaceAll(text, "no error", ""), "err") ||
		strings.HasPrefix(text, "read status return ") {
		s.Failed = true
	}
}

// DATA erase is the user's requested operation. firstboot/saveenv, cache and
// RPMB are separate outcomes, never a single misleading all-partitions bool.
type dataWipeReport struct {
	DataVerified      bool
	DataIssue         string
	CacheErased       bool
	FirstBootPrepared bool
	RPMBReset         bool
}

func (r dataWipeReport) Notice() string {
	var notes []string
	if r.DataIssue != "" {
		notes = append(notes, r.DataIssue)
	}
	if !r.CacheErased {
		notes = append(notes, "cache 附加清理未确认，不代表 DATA 擦除失败")
	}
	if !r.FirstBootPrepared {
		notes = append(notes, "首次开机标记未确认保存，请查看日志")
	}
	return strings.Join(notes, "；")
}

func (r dataWipeReport) UIState() (result, notice string) {
	result = "unconfirmed"
	if r.DataVerified {
		result = "succeeded"
	}
	return result, r.Notice()
}

func performDataWipe(run func(command, label string) bool, verify func(nand bool) error) dataWipeReport {
	marked := run("setenv firstboot 1", "标记首次开机 (firstboot=1)")
	saved := run("saveenv", "保存 firstboot (saveenv)")
	r := dataWipeReport{FirstBootPrepared: marked && saved}
	r.RPMBReset = run("rpmb_reset", "附加步骤：重置 eMMC RPMB (rpmb_reset)")
	// A failed read after an acknowledged erase must not trigger another erase.
	nand := !run("amlmmc erase data", "擦除 data 分区 (eMMC: amlmmc erase)")
	if nand && !run("nand erase.part data", "擦除 data 分区 (NAND: nand erase.part)") {
		r.DataIssue = "未收到可靠的 DATA 擦除成功回执"
	} else if err := verify(nand); err != nil {
		r.DataIssue = err.Error()
	} else {
		r.DataVerified = true
	}
	r.CacheErased = run("amlmmc erase cache", "擦除 cache 分区 (eMMC: amlmmc erase)") ||
		run("nand erase.part cache", "擦除 cache 分区 (NAND: nand erase.part)")
	return r
}

// mread exposes a length from the partition start, not the device's DATA size.
// Sample eight 128 KiB blocks. Never log the contents of the dump.
const dataProbeBytes = 8 * (128 << 10)

func (a *App) verifyDataWipe(nand bool) error {
	a.setFlash(func(f *flashState) {
		f.progress, f.stepLabel, f.wipeResult = 94, "回读 DATA", "verifying"
		f.message = "正在抽检 DATA 起始 1 MiB，请保持连接"
	})
	dir, err := os.MkdirTemp(a.binDir(), "check-")
	if err != nil {
		return fmt.Errorf("无法创建 DATA 回读临时目录")
	}
	defer os.Remove(dir)
	path := filepath.Join(dir, "probe.bin")
	defer os.Remove(path)
	if err := a.readPartition("data", path, dataProbeBytes); err != nil {
		return fmt.Errorf("DATA 回读失败或长度不足，请检查 USB 连接和回读支持")
	}
	b, err := os.ReadFile(path)
	if err != nil || len(b) != dataProbeBytes {
		return fmt.Errorf("无法校验 DATA 回读文件")
	}
	// NAND erases to FF. eMMC may also report uniformly zeroed bytes.
	if b[0] != 0xff && (nand || b[0] != 0) {
		return fmt.Errorf("DATA 起始区域未通过空白检查")
	}
	for _, value := range b {
		if value != b[0] {
			return fmt.Errorf("DATA 起始区域存在非空白数据")
		}
	}
	return nil
}
