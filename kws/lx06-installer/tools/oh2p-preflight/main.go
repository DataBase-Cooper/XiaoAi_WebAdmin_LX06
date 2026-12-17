// The default OH2P preflight build reads local firmware files only.
package main

import (
	"bytes"
	"crypto/sha256"
	"encoding/binary"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"hash/crc32"
	"io"
	"os"
	"strings"
)

const (
	stockSize   = 37822040
	stockSHA256 = "08c6c0c5e7dfd3de59a7e37b4709ad90ab84e8025c799a642730e97ef53c0eba"
	stockModel  = "OH2P"
	stockROM    = "1.62.2"
	stockID     = 20
	headerSize  = 48
	segmentHead = 48
)

var stockSegments = [...]string{
	"mico_version", "root.squashfs", "boot.img.encrypt",
	"u-boot.bin.encrypt.usb.bl2", "u-boot.bin.encrypt.usb.tpl", "dtb.img.encrypt",
}

type segment struct {
	Name   string `json:"name"`
	Bytes  int    `json:"bytes"`
	SHA256 string `json:"sha256"`
}

type report struct {
	Model            string    `json:"model"`
	ROM              string    `json:"stock_rom"`
	SHA256           string    `json:"stock_ota_sha256"`
	Segments         []segment `json:"segments"`
	USBWriteReady    bool      `json:"usb_write_ready"`
	OnlineWriteReady bool      `json:"online_write_ready"`
}

func digest(data []byte) string {
	sum := sha256.Sum256(data)
	return hex.EncodeToString(sum[:])
}

func inspectStock(input io.Reader) (report, error) {
	data, err := readStock(input)
	if err != nil {
		return report{}, err
	}
	return inspectContainer(data)
}

func readStock(input io.Reader) ([]byte, error) {
	data, err := io.ReadAll(io.LimitReader(input, stockSize+1))
	if err != nil {
		return nil, fmt.Errorf("读取固件失败: %w", err)
	}
	if len(data) < headerSize || string(data[:4]) != "HDR1" ||
		binary.LittleEndian.Uint16(data[14:16]) != stockID {
		return nil, fmt.Errorf("需要 OH2P 原厂 HDR1 固件")
	}
	if len(data) != stockSize || digest(data) != stockSHA256 {
		return nil, fmt.Errorf("仅识别已核验的 OH2P 原厂 1.62.2 完整包")
	}
	return data, nil
}

func inspectContainer(data []byte) (report, error) {
	if len(data) < headerSize {
		return report{}, fmt.Errorf("原厂固件头不完整")
	}
	trailer := int(binary.LittleEndian.Uint32(data[4:8]))
	if trailer < headerSize || trailer > len(data)-16 ||
		binary.LittleEndian.Uint32(data[trailer:]) != uint32(len(data)-trailer-16) ||
		^crc32.ChecksumIEEE(data[12:]) != binary.LittleEndian.Uint32(data[8:12]) {
		return report{}, fmt.Errorf("原厂封装的尾部或 CRC32 无效")
	}
	result := report{Model: stockModel, ROM: stockROM, SHA256: stockSHA256}
	previousEnd := headerSize
	for i, expected := range stockSegments {
		at := int(binary.LittleEndian.Uint32(data[16+i*4:]))
		if at < previousEnd || at > trailer-segmentHead ||
			binary.LittleEndian.Uint32(data[at:]) != 0xbabe {
			return report{}, fmt.Errorf("段 %s 的位置或格式无效", expected)
		}
		size := int(binary.LittleEndian.Uint32(data[at+8:]))
		name, rest, terminated := bytes.Cut(data[at+16:at+segmentHead], []byte{0})
		if !terminated || string(name) != expected || len(bytes.Trim(rest, "\x00")) != 0 ||
			size <= 0 || size > trailer-at-segmentHead {
			return report{}, fmt.Errorf("段 %s 的名称或长度无效", expected)
		}
		previousEnd = at + segmentHead + size
		payload := data[at+segmentHead : previousEnd]
		if i == 0 && (!hasOption(payload, "HARDWARE", stockModel) ||
			!hasOption(payload, "ROM", stockROM)) {
			return report{}, fmt.Errorf("包内机型或原厂版本不一致")
		}
		result.Segments = append(result.Segments, segment{expected, size, digest(payload)})
	}
	if binary.LittleEndian.Uint64(data[40:48]) != 0 {
		return report{}, fmt.Errorf("固件包含未识别的附加段")
	}
	return result, nil
}

func hasOption(payload []byte, key, value string) bool {
	for _, line := range strings.Split(string(payload), "\n") {
		fields := strings.Fields(line)
		if len(fields) == 3 && fields[0] == "option" && fields[1] == key {
			return fields[2] == "'"+value+"'"
		}
	}
	return false
}

func main() {
	if len(os.Args) == 2 && (os.Args[1] == "--check-usb" || os.Args[1] == "--restore") {
		if err := officialRestore(os.Args[1] == "--restore"); err != nil {
			fmt.Fprintln(os.Stderr, err)
			os.Exit(1)
		}
		return
	}
	if len(os.Args) != 2 {
		fmt.Fprintln(os.Stderr, "用法: OH2PPreflight <OH2P 原厂 OTA .bin 路径>")
		os.Exit(2)
	}
	file, err := os.Open(os.Args[1])
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	result, err := inspectStock(file)
	file.Close()
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	encoder := json.NewEncoder(os.Stdout)
	encoder.SetIndent("", "  ")
	if err := encoder.Encode(result); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
