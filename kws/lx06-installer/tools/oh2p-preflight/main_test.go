package main

import (
	"bytes"
	"encoding/binary"
	"hash/crc32"
	"testing"
)

func testContainer() []byte {
	data := make([]byte, headerSize)
	copy(data, "HDR1")
	binary.LittleEndian.PutUint16(data[14:], stockID)
	for i, name := range stockSegments {
		binary.LittleEndian.PutUint32(data[16+i*4:], uint32(len(data)))
		payload := []byte("example")
		if i == 0 {
			payload = []byte("option HARDWARE 'OH2P'\noption ROM '1.62.2'\n")
		}
		header := make([]byte, segmentHead)
		copy(header[16:], name)
		binary.LittleEndian.PutUint32(header, 0xbabe)
		binary.LittleEndian.PutUint32(header[8:], uint32(len(payload)))
		data = append(append(data, header...), payload...)
	}
	binary.LittleEndian.PutUint32(data[4:], uint32(len(data)))
	data = append(data, make([]byte, 16)...)
	binary.LittleEndian.PutUint32(data[8:], ^crc32.ChecksumIEEE(data[12:]))
	return data
}

func TestExactStockIdentityRequired(t *testing.T) {
	patched := testContainer()
	badID := bytes.Clone(patched)
	binary.LittleEndian.PutUint16(badID[14:], stockID+1)
	for name, data := range map[string][]byte{
		"LX06 OTA": []byte("LX06OTA1\n"), "different model": badID, "forged OH2P container": patched,
	} {
		t.Run(name, func(t *testing.T) {
			if _, err := inspectStock(bytes.NewReader(data)); err == nil {
				t.Fatal("input without the stock OTA identity was accepted")
			}
		})
	}
}

func TestMetadataAndBounds(t *testing.T) {
	data := testContainer()
	result, err := inspectContainer(data)
	if err != nil || len(result.Segments) != 6 || result.USBWriteReady || result.OnlineWriteReady {
		t.Fatalf("unexpected result %+v (%v)", result, err)
	}
	badOffset := bytes.Clone(data)
	binary.LittleEndian.PutUint32(badOffset[20:], 0xffffffff)
	binary.LittleEndian.PutUint32(badOffset[8:], ^crc32.ChecksumIEEE(badOffset[12:]))
	badMeta := bytes.ReplaceAll(data, []byte("'OH2P'"), []byte("'LX06'"))
	binary.LittleEndian.PutUint32(badMeta[8:], ^crc32.ChecksumIEEE(badMeta[12:]))
	for name, data := range map[string][]byte{
		"short header": {}, "invalid CRC": data[:len(data)-1], "offset outside file": badOffset, "mixed model": badMeta,
	} {
		t.Run(name, func(t *testing.T) {
			if _, err := inspectContainer(data); err == nil {
				t.Fatal("invalid container was parsed")
			}
		})
	}
}
