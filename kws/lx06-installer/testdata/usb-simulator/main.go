// File-only stand-in for update.exe. No device operations.
package main

import (
	"fmt"
	"os"
	"path/filepath"
	"strconv"
	"strings"
)

func main() {
	mode := os.Getenv("SIM_LX06_USB")
	if mode == "" {
		os.Exit(2)
	}
	a := os.Args[1:]
	f, e := os.OpenFile("calls", os.O_APPEND|os.O_CREATE|os.O_WRONLY, 0600)
	if e != nil {
		panic(e)
	}
	fmt.Fprintln(f, strings.Join(a, " "))
	f.Close()
	switch a[0] {
	case "identify":
		fmt.Println("Firmware Version 1")
	case "mread":
		if len(a) != 6 || a[1] != "store" || a[3] != "normal" || (a[2] != "system0" && a[2] != "data") {
			os.Exit(3)
		}
		n, _ := strconv.ParseInt(a[4], 0, 64)
		if n < 1 || n > 38<<20 {
			os.Exit(4)
		}
		data := make([]byte, n)
		if a[2] == "data" {
			if n != 1<<20 {
				os.Exit(4)
			}
			if mode != "mmczero" && mode != "nandzero" {
				for i := range data {
					data[i] = 0xff
				}
			}
			if _, err := os.Stat("old-data-marker"); err == nil {
				data[len(data)-1] = 0x42
			}
			switch mode {
			case "datashort":
				data = data[:len(data)-1]
			case "dataerr":
				fmt.Println("ERR: data read failed")
			case "datamissing":
				return
			}
		} else if filepath.Base(a[5]) == "before.bin" {
			if mode == "probe" {
				return
			}
		} else {
			data, e = os.ReadFile("written")
			if e != nil {
				panic(e)
			}
			if mode == "short" {
				data = data[1:]
			}
			if mode == "corrupt" {
				data[len(data)/2] ^= 1
			}
			if mode == "readerr" {
				fmt.Println("ERR: read failed")
			}
		}
		if e = os.WriteFile(a[5], data, 0600); e != nil {
			panic(e)
		}
	case "partition":
		if a[1] != "system0" {
			os.Exit(3)
		}
		data, e := os.ReadFile(a[2])
		if e != nil {
			panic(e)
		}
		if e = os.WriteFile("written", data, 0600); e != nil {
			panic(e)
		}
		switch mode {
		case "blank":
			return
		case "failed":
			fmt.Println("Write failed")
			return
		case "before":
			fmt.Println("ERR: write failed")
		case "err":
			fmt.Println("ERR: write failed")
			return
		case "unknown":
			fmt.Println("100%")
			return
		}
		fmt.Printf("10%%\r100%%\rTransfer Complete! total size is %d Bytes\n", len(data))
		if mode == "after" {
			fmt.Println("ERR: write failed")
		}
		if mode == "nonzero" {
			os.Exit(1)
		}
	case "bulkcmd":
		if a[1] == "amlmmc erase data" || a[1] == "nand erase.part data" {
			switch mode {
			case "silent":
				return
			case "deny":
				fmt.Println("Read status return failed:")
				return
			case "mixed":
				fmt.Println("Read status return success\nERR: device rejected command")
				return
			case "badack":
				fmt.Println("NAND erase failed\nRead status return success")
				return
			case "nand", "nandzero":
				if strings.HasPrefix(a[1], "amlmmc") {
					fmt.Println("Read status return failed:")
					return
				}
			}
			if mode != "noeffect" {
				if err := os.Remove("old-data-marker"); err != nil {
					panic(err)
				}
			}
		}
		if mode != "noack" {
			fmt.Println("Read status return success")
		}
	default:
		os.Exit(5)
	}
}
