package main

import (
	"errors"
	"io"
	"os"
	"reflect"
	"strings"
	"testing"
)

type fixtureUSB struct {
	events      []string
	parts       map[string][]byte
	stockSystem []byte
	corrupt     bool
	slotChecks  int
	slotChange  bool
}

func (usb *fixtureUSB) requireBoot0() error {
	usb.events = append(usb.events, "slot")
	usb.slotChecks++
	if usb.slotChange && usb.slotChecks > 1 {
		return errors.New("slot changed")
	}
	return nil
}

func (usb *fixtureUSB) readPartition(part string, size int, path string) error {
	usb.events = append(usb.events, "read "+part)
	prefix, available := usb.parts[part]
	if !available {
		return errors.New("partition unavailable")
	}
	file, err := os.OpenFile(path, os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0o600)
	if err != nil {
		return err
	}
	defer file.Close()
	if _, err := file.Write(prefix); err != nil {
		return err
	}
	return file.Truncate(int64(size))
}

func (usb *fixtureUSB) writeSystem0(path string) error {
	usb.events = append(usb.events, "write system0")
	data, err := os.ReadFile(path)
	if err != nil {
		return err
	}
	if !reflect.DeepEqual(data, usb.stockSystem) {
		return errors.New("unverified write payload")
	}
	if !usb.corrupt {
		usb.parts["system0"] = data
	}
	return nil
}

func TestRecoveryGateAndReadback(t *testing.T) {
	stock := stockPayloads{boot: []byte("OH2P boot"), system: []byte("OH2P stock"), dtb: []byte("OH2P DTB")}
	for _, test := range []struct {
		name        string
		write       bool
		part        string
		replace     []byte
		slotChange  bool
		corrupt     bool
		expectError bool
		expectWrite bool
	}{
		{name: "read-only"},
		{name: "restore stock and read back", write: true, expectWrite: true},
		{name: "already stock", write: true, part: "system0", replace: stock.system},
		{name: "wrong model boot", write: true, part: "boot0", replace: []byte("LX06 boot"), expectError: true},
		{name: "different DTB", write: true, part: "dtb", replace: []byte("different DTB"), expectError: true},
		{name: "no proven fallback", write: true, part: "system1", replace: []byte("modified"), expectError: true},
		{name: "boot slot changed", write: true, slotChange: true, expectError: true},
		{name: "bad readback", write: true, corrupt: true, expectError: true, expectWrite: true},
	} {
		t.Run(test.name, func(t *testing.T) {
			usb := &fixtureUSB{parts: map[string][]byte{
				"boot0": stock.boot, "boot1": stock.boot, "dtb": stock.dtb,
				"system0": []byte("modified"), "system1": stock.system,
			}, stockSystem: stock.system, slotChange: test.slotChange, corrupt: test.corrupt}
			if test.part != "" {
				usb.parts[test.part] = test.replace
			}
			err := performRecovery(usb, stock, t.TempDir(), test.write, io.Discard)
			if (err != nil) != test.expectError {
				t.Fatalf("unexpected result: %v", err)
			}
			writes := 0
			for _, event := range usb.events {
				if strings.HasPrefix(event, "write ") {
					if event != "write system0" {
						t.Fatalf("unsafe target %q", event)
					}
					writes++
				}
			}
			if (writes == 1) != test.expectWrite || writes > 1 {
				t.Fatalf("unexpected device activity %v", usb.events)
			}
			if test.expectWrite && usb.events[len(usb.events)-1] != "read system0" {
				t.Fatal("write was not followed by readback")
			}
		})
	}
}

func TestBootSlotEvidence(t *testing.T) {
	if !reportsBoot0("AmlUsbBulkCmd = printenv boot_part\r\nboot_part=boot0\r\n") {
		t.Fatal("explicit boot0 was rejected")
	}
	for _, output := range []string{
		"Read status return success", "boot_part=boot1", "boot_part=boot0\nboot_part=unknown",
	} {
		if reportsBoot0(output) {
			t.Fatalf("accepted ambiguous or non-boot0 response %q", output)
		}
	}
}
