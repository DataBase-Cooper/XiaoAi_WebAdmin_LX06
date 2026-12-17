package main

import (
	"encoding/binary"
	"fmt"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func checkReleaseSquashFS(t *testing.T, path string) {
	t.Helper()
	data, err := os.ReadFile(path)
	if err != nil {
		t.Fatal(err)
	}
	le := binary.LittleEndian
	if len(data) < 96 || len(data) > 39583744 || string(data[:4]) != "hsqs" ||
		le.Uint32(data[12:]) != 131072 || le.Uint16(data[20:]) != 4 ||
		le.Uint16(data[22:]) != 17 || le.Uint32(data[28:]) != 4 {
		t.Fatalf("invalid release SquashFS (expected XZ 128 KiB, <=39583744 bytes): %s", path)
	}
	t.Logf("%s: %d bytes, SquashFS XZ 128 KiB", filepath.Base(path), len(data))
}

func TestInstallerReleasePreflight(t *testing.T) {
	root := os.Getenv("LX06_CHECK_INSTALLER")
	if root == "" {
		t.Skip("set LX06_CHECK_INSTALLER to an extracted installer")
	}
	app := &App{root: root, dataDir: t.TempDir()}
	for _, dir := range []string{"official-ssh", "official", "official-hooked"} {
		pkg := FwPackage{ID: dir, Dir: filepath.Join(root, dir), Firmware: "root.squashfs", SSH: dir == "official-ssh"}
		if err := app.preflightPackage(pkg); err != nil {
			t.Fatalf("%s: %v", dir, err)
		}
		checkReleaseSquashFS(t, filepath.Join(pkg.Dir, pkg.Firmware))
		t.Log("verified", dir)
		if pkg.SSH && os.Getenv("LX06_CHECK_BAKE") == "1" {
			img, _, err := app.bakeSSHConf(pkg, fixedSSHConfig(), nil, func(string, ...any) {})
			if err != nil {
				t.Fatal(err)
			}
			checkReleaseSquashFS(t, img)
			if path := os.Getenv("LX06_TEST_BAKED_IMAGE"); path != "" {
				b, err := os.ReadFile(img)
				if err != nil {
					t.Fatal(err)
				}
				if err = os.WriteFile(path, b, 0600); err != nil {
					t.Fatal(err)
				}
			}
			t.Log("baked release rootfs")
		}
	}
}

func TestManifestFormats(t *testing.T) {
	dir := t.TempDir()
	p := FwPackage{Dir: dir, Firmware: "root.squashfs"}
	image := filepath.Join(dir, p.Firmware)
	if err := os.WriteFile(image, []byte("firmware"), 0600); err != nil {
		t.Fatal(err)
	}
	digest, err := sha256File(image)
	if err != nil {
		t.Fatal(err)
	}
	for _, tc := range []struct {
		row string
		ok  bool
	}{
		{"%s  root.squashfs\n", true}, {"%s  8  root.squashfs\r\n", true}, {"\ufeff%s  8  root.squashfs\n", true},
		{"%s  9  root.squashfs", false}, {"%s  invalid  root.squashfs", false}, {"%s  -1  root.squashfs", false},
		{"%s  other.squashfs", false}, {"%s  8  nested/root.squashfs", false}, {"%s  8  root.squashfs\n" + digest + "  root.squashfs", false},
		{"%s  8  root.squashfs.extra", false},
	} {
		if err := os.WriteFile(filepath.Join(dir, "SHA256SUMS.txt"), []byte(fmt.Sprintf(tc.row, digest)), 0600); err != nil {
			t.Fatal(err)
		}
		if e := (&App{}).preflightPackage(p); (e == nil) != tc.ok {
			t.Errorf("%q returned %v", tc.row, e)
		}
	}
	for _, bad := range []string{strings.Repeat("z", 64), strings.Repeat("0", 64), digest[:63]} {
		if err := os.WriteFile(filepath.Join(dir, "SHA256SUMS.txt"), []byte(bad+"  root.squashfs"), 0600); err != nil {
			t.Fatal(err)
		}
		if (&App{}).preflightPackage(p) == nil {
			t.Fatal("accepted invalid hash")
		}
	}
}
