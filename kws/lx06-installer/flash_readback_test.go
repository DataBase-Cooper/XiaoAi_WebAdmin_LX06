package main

import (
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"testing"
)

func TestUSBVerifiedWrite(t *testing.T) {
	root := filepath.Join(t.TempDir(), "中文 目录 (6)")
	a := &App{root: root}
	if err := os.MkdirAll(a.binDir(), 0700); err != nil {
		t.Fatal(err)
	}
	if b, e := exec.Command("go", "build", "-buildvcs=false", "-o", a.updateExe(), "./testdata/usb-simulator").CombinedOutput(); e != nil {
		t.Fatal(e, string(b))
	}
	img := filepath.Join(root, "root.squashfs")
	t.Run("wipe", func(t *testing.T) {
		testUSBWipe(t, a, img)
	})
	for _, mode := range []string{"ok", "blank", "unknown", "failed", "before", "after", "err", "nonzero", "probe", "short", "corrupt", "readerr", "large", "noack"} {
		t.Run(mode, func(t *testing.T) {
			t.Setenv("SIM_LX06_USB", mode)
			a.flash = &flashState{active: true, phase: phaseWrite, stepTotal: 6, cancel: make(chan struct{})}
			calls := filepath.Join(a.binDir(), "calls")
			if e := os.WriteFile(calls, nil, 0600); e != nil {
				t.Fatal(e)
			}
			if e := os.WriteFile(img, []byte("fake system0 contents"), 0600); e != nil {
				t.Fatal(e)
			}
			if mode == "large" {
				if e := os.Truncate(img, usbSystemBudget+1); e != nil {
					t.Fatal(e)
				}
			}
			if mode == "noack" {
				if a.bulkCmd("saveenv", "test") {
					t.Fatal("missing confirmation accepted")
				}
				return
			}
			if mode == "ok" && os.Getenv("LX06_CHECK_INSTALLER") != "" {
				img2 := filepath.Join(os.Getenv("LX06_CHECK_INSTALLER"), "official-ssh", "root.squashfs")
				if !a.partitionSystem0(img2) {
					t.Fatal(a.logs)
				}
			} else if got := a.partitionSystem0(img); got != (mode == "ok") {
				t.Fatalf("accepted=%v, logs=%v", got, a.logs)
			}
			b, _ := os.ReadFile(calls)
			if (mode == "probe" || mode == "large") && strings.Contains(string(b), "partition ") {
				t.Fatal("early write", string(b))
			}
			if mode == "ok" && strings.Count(string(b), "mread ") != 2 {
				t.Fatal(string(b))
			}
			dirs, _ := filepath.Glob(filepath.Join(a.binDir(), "check-*"))
			if len(dirs) > 0 {
				t.Fatal("staging leaked")
			}
		})
	}
}

func testUSBWipe(t *testing.T, a *App, img string) {
	if err := os.WriteFile(img, []byte("fake system0"), 0600); err != nil {
		t.Fatal(err)
	}
	sum, err := sha256File(img)
	if err != nil {
		t.Fatal(err)
	}
	pkg := FwPackage{ID: "official", Dir: filepath.Dir(img), Firmware: filepath.Base(img)}
	if err := os.WriteFile(filepath.Join(pkg.Dir, "SHA256SUMS.txt"), []byte(sum+"  "+pkg.Firmware), 0600); err != nil {
		t.Fatal(err)
	}
	for _, tc := range []struct {
		mode, result  string
		erases, reads int
		oldData       bool
	}{
		{"off", "skipped", 0, 0, true},
		{"corrupt", "pending", 0, 0, true},
		{"noack", "pending", 0, 0, true},
		{"nand", "succeeded", 2, 1, false},
		{"mmczero", "succeeded", 1, 1, false},
		{"deny", "unconfirmed", 2, 0, true},
		{"silent", "unconfirmed", 2, 0, true},
		{"mixed", "unconfirmed", 2, 0, true},
		{"badack", "unconfirmed", 2, 0, true},
		{"noeffect", "unconfirmed", 1, 1, true},
		{"datashort", "unconfirmed", 1, 1, false},
		{"dataerr", "unconfirmed", 1, 1, false},
		{"datamissing", "unconfirmed", 1, 1, false},
		{"nandzero", "unconfirmed", 2, 1, false},
	} {
		t.Run(tc.mode, func(t *testing.T) {
			t.Setenv("SIM_LX06_USB", tc.mode)
			calls := filepath.Join(a.binDir(), "calls")
			marker := filepath.Join(a.binDir(), "old-data-marker")
			if err := os.WriteFile(calls, nil, 0600); err != nil {
				t.Fatal(err)
			}
			if err := os.WriteFile(marker, []byte("old"), 0600); err != nil {
				t.Fatal(err)
			}
			if !a.beginFlash(pkg.ID, SSHConfig{}, nil, tc.mode == "off") {
				t.Fatal("flash start rejected")
			}
			defer a.work.Done()
			if err := a.requestFlashWipe(tc.mode != "off"); err != nil {
				t.Fatal(err)
			}
			a.runFlash(pkg)
			f := a.flash
			ok := tc.result == "skipped" || tc.result == "succeeded"
			if f.wipeResult != tc.result || !f.done || (f.phase == phaseDone) != ok || (f.progress == 100) != ok {
				t.Fatal(f.phase, f.progress, f.wipeResult, f.message)
			}
			if _, err := os.Stat(marker); (err == nil) != tc.oldData {
				t.Fatal("unexpected data state", err)
			}
			b, err := os.ReadFile(calls)
			if err != nil || strings.Count(string(b), " data\n") != tc.erases || strings.Count(string(b), "mread store data ") != tc.reads {
				t.Fatal(err, string(b))
			}
			if dirs, _ := filepath.Glob(filepath.Join(a.binDir(), "check-*")); len(dirs) != 0 {
				t.Fatal("readback files left on disk")
			}
		})
	}
}
