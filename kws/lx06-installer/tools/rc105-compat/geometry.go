package main

import (
	"fmt"
	"regexp"
	"strconv"
	"strings"
)

var partRow = regexp.MustCompile("^mtd([0-9]+):\\s+([0-9A-Fa-f]+)\\s+([0-9A-Fa-f]+)\\s+\"([a-zA-Z0-9_-]+)\"$")

// Detect unsupported layouts before starting the temporary Web88 service.
func checkGeometry(report string) error {
	var sizes [7]uint64
	var attrs [7]string
	var seen int
	names := map[string]bool{}
	expected := [7]string{"", "", "boot0", "boot1", "system0", "system1", "data"}
	original := [7]uint64{0, 0, 0x600000, 0x600000, 0x2840000, 0x2800000, 0x13c0000}
	alt := false
	for _, row := range strings.Split(report, "\n") {
		row = strings.TrimSpace(row)
		if !strings.HasPrefix(row, "mtd") {
			continue
		}
		if strings.Contains(row, " offset=") {
			var id int
			if _, err := fmt.Sscanf(row, "mtd%d", &id); err != nil || id < 0 || id > 6 || attrs[id] != "" {
				return fmt.Errorf("sysfs 编号异常")
			}
			attrs[id] = row
			continue
		}
		m := partRow.FindStringSubmatch(row)
		i := seen
		if m == nil || i >= 7 || m[1] != strconv.Itoa(i) {
			return fmt.Errorf("MTD 编号、顺序或条目异常，预期 mtd%d", i)
		}
		sz, e1 := strconv.ParseUint(m[2], 16, 32)
		er, e2 := strconv.ParseUint(m[3], 16, 32)
		if e1 != nil || e2 != nil || sz == 0 || er != 0x20000 || sz%er != 0 {
			return fmt.Errorf("mtd%d 容量或擦除块异常，要求按 0x20000 对齐", i)
		}
		if names[m[4]] || i >= 2 && m[4] != expected[i] {
			return fmt.Errorf("mtd%d 名称 %s 异常或重复，预期 %s", i, m[4], expected[i])
		}
		names[m[4]] = true
		sizes[i] = sz
		seen++
		if i >= 2 && sz != original[i] {
			if !(i == 3 && sz == 0x640000 || i == 4 && sz == 0x2800000 || i == 6 && (sz == 0x1380000 || sz == 0x1400000)) {
				return fmt.Errorf("mtd%d %s 大小 0x%08x 不在兼容范围内，RC105 原布局 0x%08x", i, m[4], sz, original[i])
			}
			alt = true
		}
	}
	if seen != 7 {
		return fmt.Errorf("MTD 条目数 %d，预期 7", seen)
	}
	if !alt {
		return nil
	}
	var offset uint64
	for i, sz := range sizes {
		if i == 2 && offset != 0x1000000 {
			return fmt.Errorf("boot0 起点不符合 16 MiB 前缀要求")
		}
		line := fmt.Sprintf("mtd%d offset=%d size=%d erasesize=131072 bad_blocks=", i, offset, sz)
		if !strings.HasPrefix(attrs[i], line) {
			return fmt.Errorf("mtd%d 的 sysfs 偏移、容量或擦除块无法独立核对，预期偏移 %d", i, offset)
		}
		if i >= 2 && i <= 5 && attrs[i] != line+"0" {
			return fmt.Errorf("mtd%d 检出坏块或无法确认坏块数为零", i)
		}
		offset += sz
	}
	if offset != 0x8000000 {
		return fmt.Errorf("分区结束地址 0x%08x，预期 0x08000000", offset)
	}
	return nil
}
