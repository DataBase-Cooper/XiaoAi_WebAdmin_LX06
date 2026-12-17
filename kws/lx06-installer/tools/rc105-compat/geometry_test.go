package main

import (
	"crypto/sha256"
	"fmt"
	"net/http"
	"net/http/httptest"
	"os"
	"strings"
	"testing"
)

func sample(variant bool) string {
	var s strings.Builder
	sizes := []int{0x400000, 0xc00000, 0x600000, 0x600000, 0x2840000, 0x2800000, 0x13c0000}
	if variant {
		sizes[3] += 0x40000
		sizes[6] -= 0x40000
	}
	off := 0
	for i, n := range []string{"bootloader", "reserved", "boot0", "boot1", "system0", "system1", "data"} {
		fmt.Fprintf(&s, "mtd%d: %08x 00020000 \"%s\"\n", i, sizes[i], n)
		fmt.Fprintf(&s, "mtd%d offset=%d size=%d erasesize=131072 bad_blocks=0\n", i, off, sizes[i])
		off += sizes[i]
	}
	return s.String()
}
func TestGeometry(t *testing.T) {
	for _, v := range []bool{true, false} {
		if err := checkGeometry(sample(v)); err != nil {
			t.Fatal(err)
		}
	}
	for _, x := range [][2]string{{"01380000", "01340000"}, {"mtd2:", "mtd1:"}, {"\"system1\"", "\"other\""}, {"mtd3 offset=", "mtd3 offset=unknown"}, {"mtd4 offset=", "mtd4 offset=1"}, {"bad_blocks=0", "bad_blocks=1"}, {"00020000", "00040000"}, {"bootloader", "data"}} {
		if checkGeometry(strings.ReplaceAll(sample(true), x[0], x[1])) == nil {
			t.Fatal(x)
		}
	}
}
func TestProductionBridge(t *testing.T) {
	if fmt.Sprintf("%x", sha256.Sum256(bridge)) != bridgeSHA || !strings.Contains(activation, bridgeSHA) || !strings.Contains(string(bridge), "d9512cf190eea1935c41a0cda0d5d46e718a0936ff1f4132d10041272b09a38e") {
		t.Fatal("production bridge checksum")
	}
	if path := os.Getenv("LX06_FIXTURE_OTA"); path != "" {
		f, err := verifiedFile(path)
		if err != nil {
			t.Fatal(err)
		}
		f.Close()
	}
}

func TestCapturedMockReport(t *testing.T) {
	if path := os.Getenv("LX06_TEST_MTD_REPORT"); path != "" {
		data, err := os.ReadFile(path)
		if err != nil {
			t.Fatal(err)
		}
		if err = checkGeometry(string(data)); err != nil {
			t.Fatal(err)
		}
	}
}

func TestLostInstallResponseReadsSameAttempt(t *testing.T) {
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.Method != "GET" || r.URL.Path != "/api/upgrade/status" {
			t.Error("unexpected request")
		}
		fmt.Fprint(w, "{\"ok\":true,\"rejection\":{\"state\":\"failed\",\"version\":\"V1\",\"attempt\":\"matched\",\"phase\":\"preflight\",\"error\":\"board1_partition_layout_mismatch\"}}")
	}))
	defer server.Close()
	err := monitor("", nil, api{server.URL, server.Client()}, reply{}, reply{Attempt: "matched", Version: "V1"})
	if err == nil || !strings.Contains(err.Error(), "board1_partition_layout_mismatch") {
		t.Fatal(err)
	}
}
