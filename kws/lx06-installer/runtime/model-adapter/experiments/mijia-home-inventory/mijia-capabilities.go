// SPDX-License-Identifier: AGPL-3.0-only
package main

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"net/http"
	"net/url"
	"os"
	"path/filepath"
	"sort"
	"strconv"
	"strings"
	"sync"
	"time"
)

const specBase = "https://miot-spec.org/miot-spec-v2/instance"
const routesPath = "/tmp/lx06-mijia-home/routes.json"

type prop struct {
	IID    int       `json:"iid"`
	Type   string    `json:"type"`
	Format string    `json:"format"`
	Access []string  `json:"access"`
	Range  []float64 `json:"value-range"`
	Values []struct {
		Value       json.RawMessage `json:"value"`
		Description string          `json:"description"`
		Comment     string          `json:"comment"`
	} `json:"value-list"`
}

type deviceSpec struct {
	Type     string `json:"type"`
	Services []struct {
		IID        int    `json:"iid"`
		Type       string `json:"type"`
		Properties []prop `json:"properties"`
	} `json:"services"`
}

type assignment struct {
	SIID, PIID     int
	Value          json.RawMessage
	Read           bool
	Min, Max, Step float64
	Unit           string
	Format         string
	// Status identifies a readable state property.  Labels maps the exact
	// MIoT JSON value to a short human-readable state for enum properties.
	// It is intentionally populated from the device's published spec rather
	// than from names guessed by the voice model.
	Status string
	Labels map[string]string
}

type deviceRoute struct {
	DID     string
	Actions map[string]assignment
}

type routeSnapshot struct {
	Home        string
	CatalogHash string
	Devices     map[string]deviceRoute
	SpeakerRoom string
	Rooms       map[string]string
}

func digest(b []byte) string      { s := sha256.Sum256(b); return hex.EncodeToString(s[:]) }
func scope(a auth, h home) string { return digest([]byte(a.UID + ":" + h.Owner + ":" + h.ID)) }

func urnName(s, kind string) string {
	p := strings.Split(s, ":")
	if len(p) < 5 || p[0] != "urn" || p[1] != "miot-spec-v2" || p[2] != kind {
		return ""
	}
	return p[3]
}

func access(p prop, method string) bool {
	for _, v := range p.Access {
		if v == method {
			return true
		}
	}
	return false
}

func choiceName(s string) string {
	s = strings.ToLower(strings.TrimSpace(s))
	return strings.NewReplacer("-", "", "_", "", " ", "").Replace(s)
}

func stateLabel(s string) string {
	switch choiceName(s) {
	case "open", "opened", "打开", "开启", "已打开", "已开启":
		return "已打开"
	case "opening", "正在打开", "开启中":
		return "正在打开"
	case "close", "closed", "关闭", "关上", "已关闭", "已关":
		return "已关闭"
	case "closing", "正在关闭", "关闭中":
		return "正在关闭"
	case "stop", "stopped", "pause", "paused", "停止", "暂停", "已暂停":
		return "已暂停"
	}
	return ""
}

func statusLabels(p prop) map[string]string {
	labels := map[string]string{}
	for _, v := range p.Values {
		key := string(bytes.TrimSpace(v.Value))
		if !json.Valid([]byte(key)) || len(key) == 0 || len(key) > 32 {
			continue
		}
		label := stateLabel(v.Description)
		if label == "" {
			label = stateLabel(v.Comment)
		}
		if label != "" {
			labels[key] = label
		}
	}
	if len(labels) == 0 {
		return nil
	}
	return labels
}

func specActions(spec deviceSpec) map[string]assignment {
	routes := map[string]assignment{}
	ambiguous := map[string]bool{}
	statusRank := 0
	add := func(name string, a assignment) {
		if ambiguous[name] {
			return
		}
		if _, ok := routes[name]; ok {
			delete(routes, name)
			ambiguous[name] = true
			return
		}
		routes[name] = a
	}
	addStatus := func(rank int, a assignment) {
		if rank <= statusRank {
			return
		}
		statusRank = rank
		routes["query_status"] = a
		delete(ambiguous, "query_status")
	}
	device := urnName(spec.Type, "device")
	// A service is selected by its declared type, never by the user's room or label.
	for _, s := range spec.Services {
		service := urnName(s.Type, "service")
		if s.IID <= 0 || s.IID > 65535 || service == "" {
			continue
		}
		primary := service == device || (device == "air-condition-outlet" && service == "air-conditioner")
		for _, p := range s.Properties {
			if p.IID <= 0 || p.IID > 65535 {
				continue
			}
			name := urnName(p.Type, "property")
			a := assignment{SIID: s.IID, PIID: p.IID, Format: p.Format}
			if name == "on" && p.Format == "bool" && access(p, "write") {
				prefix := ""
				if service == "air-fresh" || service == "fresh-air" {
					prefix = "fresh_air_"
				} else if !primary {
					continue
				}
				if prefix == "" && (strings.Contains(device, "lock") || strings.Contains(device, "door") || strings.Contains(device, "garage")) {
					continue
				}
				a.Value = json.RawMessage("true")
				add(prefix+"on", a)
				a.Value = json.RawMessage("false")
				add(prefix+"off", a)
			}
			if !primary {
				continue
			}
			if name == "motor-control" && access(p, "write") &&
				(service == "curtain" || service == "airer" || service == "motor-controller" || service == "window-opener") {
				for _, v := range p.Values {
					if _, e := strconv.ParseInt(string(v.Value), 10, 32); e != nil {
						continue
					}
					key := choiceName(v.Description)
					if key == "" {
						key = choiceName(v.Comment)
					}
					a.Value = v.Value
					switch key {
					case "open", "打开":
						add("on", a)
					case "close", "关闭":
						add("off", a)
					case "up", "raise", "上升":
						add("raise", a)
					case "down", "lower", "下降":
						add("lower", a)
					case "stop", "pause", "停止", "暂停":
						add("stop", a)
					}
				}
			}
			if name == "mode" && service == "air-conditioner" && access(p, "write") {
				for _, v := range p.Values {
					if _, e := strconv.ParseInt(string(v.Value), 10, 32); e != nil {
						continue
					}
					a.Value = v.Value
					switch choiceName(v.Description) {
					case "cool", "cooling":
						add("mode:cool", a)
					case "heat", "heating":
						add("mode:heat", a)
					case "auto":
						add("mode:auto", a)
					case "dry", "dehumidify", "dehumidification":
						add("mode:dry", a)
					case "fan", "fanonly":
						add("mode:fan", a)
					}
				}
			}
			if (name == "target-temperature" || name == "brightness") && access(p, "write") && len(p.Range) == 3 &&
				p.Range[0] >= -100 && p.Range[1] <= 1000 && p.Range[1] >= p.Range[0] && p.Range[2] > 0 &&
				p.Range[2] <= p.Range[1]-p.Range[0] {
				a.Min, a.Max, a.Step = p.Range[0], p.Range[1], p.Range[2]
				if name == "target-temperature" {
					add("temperature", a)
				} else {
					add("brightness", a)
				}
			}
			if access(p, "read") {
				a.Read = true
				switch name {
				case "temperature":
					a.Unit = "摄氏度"
					add("query_temperature", a)
				case "target-temperature":
					a.Unit = "摄氏度"
					add("query_target_temperature", a)
				case "on":
					if p.Format == "bool" {
						a.Status = "bool"
						addStatus(2, a)
					}
				case "status", "motor-control":
					if labels := statusLabels(p); labels != nil {
						a.Status, a.Labels = "enum", labels
						addStatus(3, a)
					}
				case "current-position":
					if (service == "curtain" || service == "airer" || service == "window-opener") &&
						(p.Format == "uint8" || p.Format == "uint16" || p.Format == "int8" || p.Format == "int16" || p.Format == "float") {
						a.Status = "position"
						addStatus(1, a)
					}
				}
			}
		}
	}
	return routes
}

func fetchSpec(ctx context.Context, client *http.Client, typ string) map[string]assignment {
	if len(typ) > 170 || urnName(typ, "device") == "" || strings.ContainsAny(typ, " \t\r\n") {
		return nil
	}
	ctx, cancel := context.WithTimeout(ctx, 1900*time.Millisecond)
	defer cancel()
	r, e := http.NewRequestWithContext(ctx, http.MethodGet, specBase+"?type="+url.QueryEscape(typ), nil)
	if e != nil {
		return nil
	}
	res, e := client.Do(r)
	if e != nil {
		return nil
	}
	defer res.Body.Close()
	if res.StatusCode != http.StatusOK {
		return nil
	}
	data, e := bounded(res.Body, 96*1024)
	var spec deviceSpec
	if e != nil || json.Unmarshal(data, &spec) != nil || spec.Type != typ || len(spec.Services) > 128 {
		return nil
	}
	return specActions(spec)
}

func collectSpecs(ctx context.Context, types map[string]string) map[string]map[string]assignment {
	client := &http.Client{Transport: &http.Transport{MaxIdleConnsPerHost: 3, MaxResponseHeaderBytes: 16 * 1024},
		CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }}
	defer client.CloseIdleConnections()
	wanted := map[string]bool{}
	for _, s := range types {
		if s != "" {
			wanted[s] = true
		}
	}
	queue := make(chan string, len(wanted))
	for s := range wanted {
		queue <- s
	}
	close(queue)
	result := map[string]map[string]assignment{}
	var wg sync.WaitGroup
	var mu sync.Mutex
	for i := 0; i < 3; i++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			for typ := range queue {
				if ctx.Err() != nil {
					return
				}
				if a := fetchSpec(ctx, client, typ); a != nil {
					mu.Lock()
					result[typ] = a
					mu.Unlock()
				}
			}
		}()
	}
	wg.Wait()
	return result
}

func writeCatalogWithRoutes(ctx context.Context, a auth, h home, rows []byte, types map[string]string, scenes []manualScene, rooms map[string]string, speakerRoom string) error {
	var out bytes.Buffer
	out.WriteString("LX06-HOME-1\n")
	lines := strings.Split(strings.TrimSuffix(string(rows), "\n"), "\n")
	if len(lines) == 0 || lines[0] != "LX06-HOME-1" {
		return errReply
	}
	ctx, cancel := context.WithTimeout(ctx, 9*time.Second)
	defer cancel()
	specs := collectSpecs(ctx, types)
	routes := routeSnapshot{Home: scope(a, h), Devices: map[string]deviceRoute{}, SpeakerRoom: speakerRoom}
	if speakerRoom != "" {
		routes.Rooms = map[string]string{}
	}
	for _, line := range lines[1:] {
		v := strings.Split(line, "\t")
		if len(v) != 6 {
			return errReply
		}
		if room := rooms[v[5]]; routes.Rooms != nil && room != "" {
			routes.Rooms[v[0]] = room
		}
		if actions, ok := specs[types[v[5]]]; ok && len(actions) > 0 {
			routes.Devices[v[0]] = deviceRoute{DID: v[5], Actions: actions}
			set := map[string]bool{}
			var caps []string
			for k := range actions {
				cap := strings.SplitN(k, ":", 2)[0]
				if !set[cap] {
					caps = append(caps, cap)
					set[cap] = true
				}
			}
			sort.Strings(caps)
			v[1] = strings.Join(caps, ",")
			if t, ok := actions["temperature"]; ok {
				v[2] = strconv.FormatFloat(t.Min, 'f', -1, 64)
				v[3] = strconv.FormatFloat(t.Max, 'f', -1, 64)
			}
		}
		fmt.Fprintln(&out, strings.Join(v[:5], "\t"))
	}
	seen := map[string]bool{}
	for _, s := range scenes {
		if !seen[s.Name] {
			fmt.Fprintf(&out, "%s\tscene\t-\t-\tunknown\n", s.Name)
			seen[s.Name] = true
		}
	}
	if out.Len() > 16*1024-1 {
		return errReply
	}
	routes.CatalogHash = digest(out.Bytes())
	f, e := os.CreateTemp(filepath.Dir(routesPath), "routes-*")
	if e != nil {
		return e
	}
	defer os.Remove(f.Name())
	e = json.NewEncoder(f).Encode(routes)
	if closeErr := f.Close(); e == nil {
		e = closeErr
	}
	if e != nil {
		return e
	}
	if e = os.Rename(f.Name(), routesPath); e != nil {
		return e
	}
	_, e = os.Stdout.Write(out.Bytes())
	return e
}

func readPrivate(path string, size int64) ([]byte, error) {
	f, e := os.Open(path)
	if e != nil {
		return nil, e
	}
	defer f.Close()
	fi, e := f.Stat()
	if e != nil || !fi.Mode().IsRegular() || fi.Mode().Perm()&0077 != 0 {
		return nil, errReply
	}
	return bounded(f, size)
}

// Use the same authenticated, hash-bound snapshot as device execution. Never
// request the home inventory again just to clarify a spoken device name.
func roomOptions(s routeSnapshot, cat []byte, action, target string) []string {
	if !homeLabel(s.SpeakerRoom) || len(target) > 96 {
		return nil
	}
	kind := ""
	for _, k := range []string{"净化器", "热水器", "饮水机", "晾衣架", "窗帘", "空调", "风扇", "电视", "灯"} {
		if strings.Contains(target, k) {
			kind = k
			break
		}
	}
	var options []string
	for _, row := range strings.Split(string(cat), "\n") {
		v := strings.Split(row, "	")
		if len(v) != 5 || s.Rooms[v[0]] != s.SpeakerRoom || v[1] == "scene" || !homeLabel(v[0]) ||
			strings.Contains(v[0], "门禁") || strings.Contains(v[0], "门锁") || strings.Contains(v[0], "道闸") ||
			strings.Contains(v[0], "闸机") || strings.HasSuffix(v[0], "门") ||
			(kind != "" && !strings.Contains(v[0], kind)) ||
			(v[1] == "none" && action != "on" && action != "off") {
			continue
		}
		if v[1] != "none" && !strings.Contains(","+v[1]+",", ","+action+",") {
			continue
		}
		options = append(options, v[0])
	}
	sort.Strings(options)
	return options
}

func reportRoomOptions(a auth, action, device string) error {
	h, e := choose(a)
	cat, e2 := readPrivate(catalogPath, 16*1024)
	raw, e3 := readPrivate(routesPath, 144*1024)
	var s routeSnapshot
	if e != nil || e2 != nil || e3 != nil || json.Unmarshal(raw, &s) != nil || s.Home != scope(a, h) || s.CatalogHash != digest(cat) {
		return errReply
	}
	options := roomOptions(s, cat, action, device)
	if len(options) == 0 {
		return errReply
	}
	extra := ""
	if len(options) > 3 {
		options = options[:3]
		extra = "等"
	}
	fmt.Printf("音箱在%s。该房间可选：%s%s。请说出要操作的设备名称，暂未执行。\n", s.SpeakerRoom, strings.Join(options, "、"), extra)
	return nil
}

// Some devices distinguish a JSON integer from a floating-point value even
// when they represent the same temperature. A fractional step identifies
// floating-point properties in cached indexes written before Format existed.
func propertyNumber(p assignment, v float64) json.RawMessage {
	s := strconv.FormatFloat(v, 'f', -1, 64)
	if (p.Format == "float" || p.Format == "double" ||
		(p.Format == "" && p.Step != float64(int64(p.Step)))) && !strings.Contains(s, ".") {
		s += ".0"
	}
	return json.RawMessage(s)
}

func statusMessage(p assignment, raw json.RawMessage) string {
	value := string(bytes.TrimSpace(raw))
	switch p.Status {
	case "bool":
		switch value {
		case "true":
			return "已开启"
		case "false":
			return "已关闭"
		}
	case "enum":
		return p.Labels[value]
	case "position":
		v, err := strconv.ParseFloat(value, 64)
		if err != nil || v < 0 || v > 100 {
			return ""
		}
		if v == 0 {
			return "已关闭"
		}
		if v == 100 {
			return "已打开"
		}
		return "开合度 " + strconv.FormatFloat(v, 'f', -1, 64) + "%"
	}
	return ""
}

func runDevice(ctx context.Context, c *cloud, a auth, action, name, value string) {
	h, e := choose(a)
	cat, e2 := readPrivate(catalogPath, 16*1024)
	raw, e3 := readPrivate(routesPath, 144*1024)
	var snapshot routeSnapshot
	if e != nil || e2 != nil || e3 != nil || json.Unmarshal(raw, &snapshot) != nil || snapshot.Home != scope(a, h) || snapshot.CatalogHash != digest(cat) {
		sceneResult(1, "unavailable", "米家能力索引未同步，请更新米家设备。")
		return
	}
	route, ok := snapshot.Devices[name]
	key := action
	if action == "mode" {
		key += ":" + value
	}
	prop, allowed := route.Actions[key]
	if !ok || !allowed {
		sceneResult(1, "unsupported", "该设备的规格未公布此操作，没有执行。")
		return
	}
	params := map[string]any{"did": route.DID, "siid": prop.SIID, "piid": prop.PIID}
	verb := "set"
	req := map[string]any{"params": []any{params}}
	if prop.Read {
		verb = "get"
		req["datasource"] = 1
	} else if len(prop.Value) != 0 && !bytes.Equal(prop.Value, []byte("null")) {
		params["value"] = prop.Value
	} else {
		v, e := strconv.ParseFloat(value, 64)
		if e != nil || !(v >= prop.Min && v <= prop.Max) {
			sceneResult(1, "invalid", "设置值超出设备公布范围。")
			return
		}
		steps := (v - prop.Min) / prop.Step
		if delta := steps - float64(int64(steps+0.5)); delta < -1e-6 || delta > 1e-6 {
			sceneResult(1, "invalid", "设置值不符合设备公布步长。")
			return
		}
		params["value"] = propertyNumber(prop, v)
	}
	raw, e = c.mi(ctx, a, "/miotspec/prop/"+verb, req)
	var result []struct {
		DID        string
		SIID, PIID int
		Code       *int
		Value      json.RawMessage
	}
	if e != nil || json.Unmarshal(raw, &result) != nil || len(result) != 1 || result[0].DID != route.DID || result[0].SIID != prop.SIID || result[0].PIID != prop.PIID || result[0].Code == nil {
		sceneResult(1, "unconfirmed", "没有收到该设备的有效米家回执，不会自动重试。")
		return
	}
	answer := result[0]
	code := *answer.Code
	if code < 0 || code > 1 {
		sceneResult(1, "failed", "米家设备返回错误（"+strconv.Itoa(code)+"），操作未确认。")
		return
	}
	if prop.Read {
		if code != 0 || len(answer.Value) == 0 {
			sceneResult(1, "unconfirmed", "米家未返回设备实时读数。")
			return
		}
		message := ""
		if prop.Unit != "" {
			if _, e := strconv.ParseFloat(string(answer.Value), 64); e == nil {
				message = string(answer.Value) + prop.Unit
			}
		} else if action == "query_status" {
			message = statusMessage(prop, answer.Value)
		}
		if message == "" {
			sceneResult(1, "unconfirmed", "米家返回了无法识别的状态。")
			return
		}
		sceneResult(0, "confirmed", name+"："+message+"。")
		return
	}
	sceneResult(0, "accepted", "米家已受理该设备指令，未进行状态回读。")
}
