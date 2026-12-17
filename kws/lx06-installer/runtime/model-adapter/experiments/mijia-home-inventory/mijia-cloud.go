// SPDX-License-Identifier: AGPL-3.0-only
// Mi Home catalog and manual scenes. Protocol reference: Do1e/mijia-api.
package main

import (
	"bytes"
	"compress/gzip"
	"context"
	"crypto/rand"
	"crypto/rc4"
	"crypto/sha1"
	"crypto/sha256"
	"encoding/base64"
	"encoding/binary"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"image/png"
	"io"
	"net/http"
	"net/http/cookiejar"
	"net/url"
	"os"
	"os/exec"
	"path/filepath"
	"strconv"
	"strings"
	"syscall"
	"time"
	"unicode"
	"unicode/utf8"
)

const (
	account     = "https://account.xiaomi.com"
	apiBase     = "https://api.mijia.tech/app"
	stateDir    = "/data/lx06/mijia-account"
	catalogPath = "/tmp/lx06-mijia-home/catalog"
	maxReply    = 192 * 1024
	ua          = "LX06-Inventory/0.1"
)

var (
	b64       = base64.StdEncoding
	errReply  = errors.New("invalid response")
	errAuth   = errors.New("cloud session is unavailable")
	errNoHome = errors.New("select a home")
	errBusy   = errors.New("already busy")
	errHomes  = errors.New("invalid home list")
)

// Only numeric provider codes and fixed stage names reach Web88.
type providerStatus struct {
	stage string
	code  int
}

func (e providerStatus) Error() string { return fmt.Sprintf("%s %d", e.stage, e.code) }
func (e providerStatus) Unwrap() error {
	if e.code == 401 || e.code == 403 || (e.stage == "API" && e.code == -6) {
		return errAuth
	}
	return errReply
}

type auth struct {
	UID, CloudUID, Token, Secret, Device string
	Homes                                []home
	Selected                             string
}
type home struct{ ID, Owner, Name, Choice string }
type cloud struct {
	client        *http.Client
	account, base string
}
type reply struct {
	Code   *int            `json:"code"`
	Result json.RawMessage `json:"result"`
}
type qrLogin struct {
	Code *int
	QR   string
	LP   string
}
type approved struct {
	Code                                       *int
	Location, Ssecurity, CUserID, ServiceToken string
	UserID                                     json.RawMessage
}
type option struct {
	Value string `json:"value"`
	Label string `json:"label"`
}

func event(v any)      { _ = json.NewEncoder(os.Stdout).Encode(v) }
func message(s string) { event(map[string]string{"message": s}) }

func newCloud() *cloud {
	jar, _ := cookiejar.New(nil)
	transport := &http.Transport{DisableKeepAlives: true, MaxResponseHeaderBytes: 32 * 1024}
	return &cloud{client: &http.Client{Transport: transport, Jar: jar,
		CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }}, account: account, base: apiBase}
}

func bounded(r io.Reader, n int64) ([]byte, error) {
	b, e := io.ReadAll(io.LimitReader(r, n+1))
	if e != nil || int64(len(b)) > n {
		return nil, errReply
	}
	return b, nil
}

func (c *cloud) request(ctx context.Context, method, target string, body io.Reader, headers http.Header, limit int64) ([]byte, []*http.Cookie, error) {
	r, e := http.NewRequestWithContext(ctx, method, target, body)
	if e != nil {
		return nil, nil, errReply
	}
	r.Header.Set("User-Agent", ua)
	for k, v := range headers {
		r.Header[k] = v
	}
	s, e := c.client.Do(r)
	if e != nil {
		return nil, nil, e
	}
	defer s.Body.Close()
	// Accept the service cookie on the allowlisted STS redirect without
	// following its destination. The homes API validates the session next.
	if r.URL.Host == "sts.api.mijia.tech" && r.URL.Path == "/mijia/sts" && s.StatusCode >= 300 && s.StatusCode < 400 {
		return nil, s.Cookies(), nil
	}
	if s.StatusCode != 200 {
		return nil, nil, providerStatus{"HTTP", s.StatusCode}
	}
	b, e := bounded(s.Body, limit)
	return b, s.Cookies(), e
}

func parseAccount(b []byte, v any) error {
	if json.Unmarshal(bytes.TrimPrefix(bytes.TrimSpace(b), []byte("&&&START&&&")), v) != nil {
		return errReply
	}
	return nil
}

func validURL(raw string, hosts []string, path string) (*url.URL, error) {
	u, e := url.Parse(raw)
	if e != nil || len(raw) > 2048 || u.Scheme != "https" || u.User != nil || u.Fragment != "" || u.EscapedPath() != u.Path || u.Path != path || u.RawQuery == "" {
		return nil, errReply
	}
	for _, h := range hosts {
		if u.Host == h {
			return u, nil
		}
	}
	return nil, errReply
}

func randomHex(n int) (string, error) {
	b := make([]byte, n)
	if _, e := rand.Read(b); e != nil {
		return "", e
	}
	return hex.EncodeToString(b), nil
}

func numeric(raw json.RawMessage) (string, error) {
	s := string(raw)
	if len(s) > 1 && s[0] == '"' {
		if json.Unmarshal(raw, &s) != nil {
			return "", errReply
		}
	}
	n, e := strconv.ParseUint(s, 10, 64)
	if e != nil || n == 0 || strconv.FormatUint(n, 10) != s {
		return "", errReply
	}
	return s, nil
}

func safeCookie(s string, max int) bool {
	if len(s) == 0 || len(s) > max {
		return false
	}
	for _, c := range s {
		if !(c >= '0' && c <= '9' || c >= 'A' && c <= 'Z' || c >= 'a' && c <= 'z' || strings.ContainsRune("%_-.=+/:", c)) {
			return false
		}
	}
	return true
}

func checkAuth(a auth) bool {
	secret, e := b64.DecodeString(a.Secret)
	return e == nil && len(secret) >= 16 && len(secret) <= 64 && safeCookie(a.UID, 64) && safeCookie(a.CloudUID, 256) && safeCookie(a.Token, 1024) && safeCookie(a.Device, 64)
}

func (c *cloud) issue(ctx context.Context) (qrLogin, string, []byte, error) {
	var q qrLogin
	dev, e := randomHex(8)
	if e != nil {
		return q, "", nil, e
	}
	head := http.Header{"Cookie": {"deviceId=" + dev + "; uLocale=zh_CN"}}
	b, _, e := c.request(ctx, "GET", c.account+"/pass/serviceLogin?_json=true&sid=mijia&_locale=zh_CN", nil, head, 16384)
	var loc struct{ Location string }
	if e != nil || parseAccount(b, &loc) != nil {
		return q, "", nil, errReply
	}
	u, e := validURL(loc.Location, []string{"account.xiaomi.com"}, "/fe/service/login")
	if e != nil {
		return q, "", nil, e
	}
	v := u.Query()
	v.Set("_qrsize", "160")
	v.Set("_hasLogo", "false")
	v.Set("theme", "")
	v.Set("bizDeviceType", "")
	v.Set("_dc", strconv.FormatInt(time.Now().UnixMilli(), 10))
	b, _, e = c.request(ctx, "GET", c.account+"/longPolling/loginUrl?"+v.Encode(), nil, nil, 16384)
	if e != nil || parseAccount(b, &q) != nil || q.Code == nil || *q.Code != 0 {
		return q, "", nil, errReply
	}
	image, e := validURL(q.QR, []string{"account.xiaomi.com"}, "/pass/qr/login")
	if e != nil {
		return q, "", nil, e
	}
	if _, e = validURL(q.LP, []string{"c1.lp.account.xiaomi.com", "c2.lp.account.xiaomi.com", "c3.lp.account.xiaomi.com"}, "/lp/s"); e != nil {
		return q, "", nil, e
	}
	b, _, e = c.request(ctx, "GET", image.String(), nil, nil, 4608)
	if e != nil {
		return q, "", nil, e
	}
	cfg, e := png.DecodeConfig(bytes.NewReader(b))
	if e != nil || cfg.Width != cfg.Height || cfg.Width < 100 || cfg.Width > 240 {
		return q, "", nil, errReply
	}
	if _, e = png.Decode(bytes.NewReader(b)); e != nil {
		return q, "", nil, errReply
	}
	return q, dev, b, nil
}

func (c *cloud) finish(ctx context.Context, q qrLogin, device string) (auth, error) {
	var a auth
	var p approved
	b, _, e := c.request(ctx, "GET", q.LP, nil, nil, 16384)
	if e != nil {
		return a, errors.New("未收到扫码授权回执，请重新扫码。")
	}
	if parseAccount(b, &p) != nil || (p.Code != nil && *p.Code != 0) {
		return a, errors.New("小米未返回有效授权，请在米家 App 确认后重试。")
	}
	cb, e := validURL(p.Location, []string{"sts.api.mijia.tech"}, "/mijia/sts")
	if e != nil {
		return a, errors.New("手机已确认，但米家服务回调格式不匹配。未保存登录。")
	}
	_, cookies, e := c.request(ctx, "GET", cb.String(), nil, nil, 16384)
	if e != nil {
		return a, errors.New("手机已确认，但米家服务未完成换取会话。未保存登录。")
	}
	uid, _ := numeric(p.UserID)
	a = auth{UID: uid, CloudUID: p.CUserID, Secret: p.Ssecurity, Token: p.ServiceToken, Device: device}
	var service, alternate string
	for _, v := range cookies {
		switch v.Name {
		case "serviceToken":
			service = v.Value
		case "yetAnotherServiceToken":
			alternate = v.Value
		case "cUserId":
			a.CloudUID = v.Value
		case "userId":
			if a.UID == "" {
				a.UID = v.Value
			}
		}
	}
	if service != "" {
		a.Token = service
	} else if alternate != "" {
		a.Token = alternate
	}
	if !checkAuth(a) {
		return auth{}, errors.New("手机已确认，但米家服务会话不完整。未保存登录。")
	}
	return a, nil
}

func signedNonce(secret string, nonce []byte) ([]byte, error) {
	s, e := b64.DecodeString(secret)
	if e != nil || len(s) < 16 || len(s) > 64 {
		return nil, errAuth
	}
	h := sha256.New()
	h.Write(s)
	h.Write(nonce)
	return h.Sum(nil), nil
}

// The Xiaomi API uses RC4-drop1024 inside TLS. This is provider wire
// compatibility, not a transport or credential-storage encryption scheme.
func wireCrypt(key, data []byte) []byte {
	c, _ := rc4.NewCipher(key)
	junk := make([]byte, 1024)
	c.XORKeyStream(junk, junk)
	out := make([]byte, len(data))
	c.XORKeyStream(out, data)
	return out
}

func sign(path string, key []byte, pairs ...string) string {
	a := []string{"POST", path}
	a = append(a, pairs...)
	a = append(a, b64.EncodeToString(key))
	s := sha1.Sum([]byte(strings.Join(a, "&")))
	return b64.EncodeToString(s[:])
}

func encodedRequest(path string, secret string, payload, nonce []byte) (url.Values, []byte, error) {
	key, e := signedNonce(secret, nonce)
	if e != nil {
		return nil, nil, e
	}
	hash := sign(path, key, "data="+string(payload))
	d := b64.EncodeToString(wireCrypt(key, payload))
	h := b64.EncodeToString(wireCrypt(key, []byte(hash)))
	v := url.Values{"data": {d}, "rc4_hash__": {h}, "signature": {sign(path, key, "data="+d, "rc4_hash__="+h)}, "ssecurity": {secret}, "_nonce": {b64.EncodeToString(nonce)}}
	return v, key, nil
}

func (c *cloud) mi(ctx context.Context, a auth, path string, payload any) (json.RawMessage, error) {
	if !checkAuth(a) {
		return nil, errAuth
	}
	b, e := json.Marshal(payload)
	if e != nil {
		return nil, errReply
	}
	var nonce [12]byte
	if _, e = rand.Read(nonce[:8]); e != nil {
		return nil, e
	}
	binary.BigEndian.PutUint32(nonce[8:], uint32(time.Now().Unix()/60))
	v, key, e := encodedRequest(path, a.Secret, b, nonce[:])
	if e != nil {
		return nil, e
	}
	h := http.Header{"Content-Type": {"application/x-www-form-urlencoded"}, "Accept-Encoding": {"identity"}, "Miot-Accept-Encoding": {"GZIP"}, "Miot-Encrypt-Algorithm": {"ENCRYPT-RC4"}, "X-Xiaomi-Protocal-Flag-Cli": {"PROTOCAL-HTTP2"}, "Cookie": {"cUserId=" + a.CloudUID + "; serviceToken=" + a.Token + "; yetAnotherServiceToken=" + a.Token + "; PassportDeviceId=" + a.Device + "; locale=zh_CN; countryCode=CN; timezone_id=Asia/Shanghai; timezone=GMT+08:00; is_daylight=0; dst_offset=0; channel=MI_APP_STORE"}}
	// The login cookie jar is for the authorization endpoints. Do not let
	// it append a second set of service cookies to signed API requests.
	api := *c
	client := *c.client
	client.Jar = nil
	api.client = &client
	r, _, e := api.request(ctx, "POST", c.base+path, strings.NewReader(v.Encode()), h, maxReply)
	if e != nil {
		return nil, e
	}
	var out reply
	if json.Unmarshal(r, &out) != nil {
		x, e := b64.DecodeString(string(bytes.TrimSpace(r)))
		if e != nil {
			return nil, errReply
		}
		x = wireCrypt(key, x)
		if len(x) >= 2 && x[0] == 0x1f && x[1] == 0x8b {
			g, e := gzip.NewReader(bytes.NewReader(x))
			if e != nil {
				return nil, errReply
			}
			x, e = bounded(g, maxReply)
			g.Close()
			if e != nil {
				return nil, errReply
			}
		}
		if json.Unmarshal(x, &out) != nil {
			return nil, errReply
		}
	}
	if out.Code != nil && *out.Code != 0 {
		return nil, providerStatus{"API", *out.Code}
	}
	if len(out.Result) == 0 || string(out.Result) == "null" {
		return nil, errReply
	}
	return out.Result, nil
}

func homeLabel(s string) bool {
	if len(s) == 0 || len(s) > 96 || !utf8.ValidString(s) {
		return false
	}
	for _, r := range s {
		if unicode.IsControl(r) || unicode.Is(unicode.Cf, r) || r == '\u2028' || r == '\u2029' {
			return false
		}
	}
	return true
}

func (c *cloud) homes(ctx context.Context, a auth) ([]home, json.RawMessage, error) {
	r, e := c.mi(ctx, a, "/v2/homeroom/gethome_merged", map[string]any{"fg": true, "fetch_share": true, "fetch_share_dev": true, "fetch_cariot": true, "limit": 300, "app_ver": 7, "plat_form": 0})
	if e != nil {
		return nil, nil, e
	}
	type row struct {
		ID, UID json.RawMessage
		Name    string
	}
	var data struct {
		Lists  []row `json:"homelist"`
		Shared []row `json:"share_home_list"`
		More   bool  `json:"has_more"`
	}
	if json.Unmarshal(r, &data) != nil || data.More || data.Lists == nil || len(data.Lists)+len(data.Shared) > 24 {
		return nil, nil, errHomes
	}
	list := []home{}
	seen := map[string]bool{}
	for _, group := range [][]row{data.Lists, data.Shared} {
		for _, x := range group {
			id, e := numeric(x.ID)
			if e != nil {
				return nil, nil, errHomes
			}
			owner, e := numeric(x.UID)
			if e != nil {
				return nil, nil, errHomes
			}
			if seen[id] {
				continue
			}
			seen[id] = true
			if !homeLabel(x.Name) {
				x.Name = "未命名家庭"
			}
			list = append(list, home{ID: id, Owner: owner, Name: x.Name})
		}
	}
	return list, r, nil
}

func prepState(dir string) error {
	if e := os.Mkdir(dir, 0700); e != nil && !errors.Is(e, os.ErrExist) {
		return e
	}
	s, e := os.Lstat(dir)
	if e != nil || !s.IsDir() || s.Mode().Perm() != 0700 {
		return errAuth
	}
	st, ok := s.Sys().(*syscall.Stat_t)
	if !ok || st.Uid != uint32(os.Geteuid()) {
		return errAuth
	}
	return nil
}

func lockState(dir string) (*os.File, error) {
	if e := prepState(dir); e != nil {
		return nil, e
	}
	fd, e := syscall.Open(filepath.Join(dir, "lock"), syscall.O_CREAT|syscall.O_RDWR|syscall.O_NOFOLLOW|syscall.O_CLOEXEC|syscall.O_NONBLOCK, 0600)
	if e != nil {
		return nil, e
	}
	f := os.NewFile(uintptr(fd), "lock")
	var st syscall.Stat_t
	if syscall.Fstat(fd, &st) != nil || st.Mode&syscall.S_IFMT != syscall.S_IFREG || st.Uid != uint32(os.Geteuid()) || syscall.Flock(fd, syscall.LOCK_EX|syscall.LOCK_NB) != nil {
		f.Close()
		return nil, errBusy
	}
	return f, nil
}

func readAuth(dir string) (auth, error) {
	var a auth
	fd, e := syscall.Open(filepath.Join(dir, "auth.json"), syscall.O_RDONLY|syscall.O_NOFOLLOW|syscall.O_CLOEXEC|syscall.O_NONBLOCK, 0)
	if e != nil {
		return a, errAuth
	}
	f := os.NewFile(uintptr(fd), "auth")
	defer f.Close()
	var st syscall.Stat_t
	if syscall.Fstat(fd, &st) != nil || st.Mode&syscall.S_IFMT != syscall.S_IFREG || st.Mode&0777 != 0600 || st.Uid != uint32(os.Geteuid()) || st.Nlink != 1 {
		return a, errAuth
	}
	b, e := bounded(f, 16384)
	if e != nil || json.Unmarshal(b, &a) != nil || !checkAuth(a) || len(a.Homes) > 24 {
		return auth{}, errAuth
	}
	return a, nil
}

func writeAuth(dir string, a auth) error {
	f, e := os.CreateTemp(dir, ".auth-")
	if e != nil {
		return e
	}
	path := f.Name()
	defer os.Remove(path)
	e = json.NewEncoder(f).Encode(a)
	if e == nil {
		e = f.Sync()
	}
	if c := f.Close(); e == nil {
		e = c
	}
	if e != nil {
		return e
	}
	if dir == stateDir {
		if e = forgetCatalog(); e != nil {
			return e
		}
	}
	return os.Rename(path, filepath.Join(dir, "auth.json"))
}

func forgetCatalog() error {
	if e := os.Remove(catalogPath); e != nil && !errors.Is(e, os.ErrNotExist) {
		return e
	}
	if e := os.Remove(routesPath); e != nil && !errors.Is(e, os.ErrNotExist) {
		return e
	}
	return nil
}

func choose(a auth) (home, error) {
	for _, h := range a.Homes {
		if h.Choice == a.Selected && h.Choice != "" {
			return h, nil
		}
	}
	return home{}, errNoHome
}

func reportHomes(a auth, s string) {
	ops := []option{}
	counts := map[string]int{}
	for _, h := range a.Homes {
		counts[h.Name]++
	}
	for i, h := range a.Homes {
		label := h.Name
		if counts[label] > 1 {
			label += fmt.Sprintf("（%d）", i+1)
		}
		ops = append(ops, option{Value: h.Choice, Label: label})
	}
	if len(ops) == 0 {
		ops = append(ops, option{Value: "none", Label: "无可用家庭"})
	}
	selected := a.Selected
	if _, e := choose(a); e != nil {
		selected = "none"
		if len(a.Homes) > 0 {
			ops = append([]option{{Value: "none", Label: "请选择家庭"}}, ops...)
		}
	}
	event(map[string]any{"message": s, "options": map[string]any{"home_choice": ops}, "values": map[string]string{"home_choice": selected}})
}

func homeReadError(e error) string {
	var provider providerStatus
	switch {
	case errors.As(e, &provider):
		return "米家家庭接口返回 " + provider.Error() + "。"
	case errors.Is(e, errHomes):
		return "米家返回了无法识别的家庭清单。"
	case errors.Is(e, errReply):
		return "米家家庭接口响应无法解析。"
	case errors.Is(e, context.DeadlineExceeded):
		return "读取米家家庭超时。"
	default:
		return "连接米家家庭接口失败。"
	}
}

func loadHomeChoices(ctx context.Context, c *cloud, a auth) (auth, error) {
	homes, _, e := c.homes(ctx, a)
	if e != nil {
		return a, e
	}
	for i := range homes {
		homes[i].Choice, e = randomHex(8)
		if e != nil {
			return a, e
		}
	}
	a.Homes, a.Selected = homes, ""
	if len(homes) == 1 {
		a.Selected = homes[0].Choice
	}
	return a, nil
}

func reportHomeSetup(a auth) {
	switch len(a.Homes) {
	case 0:
		reportHomes(a, "米家已登录，但该账号没有可用家庭。")
	case 1:
		reportHomes(a, "米家已登录，正在读取设备。")
	default:
		reportHomes(a, "米家已登录。选择家庭后将自动保存。")
	}
}

func roomMembership(raw []byte, homeID, speakerID string) (map[string]string, string) {
	type room struct {
		Name string
		Dids []json.RawMessage
	}
	type entry struct {
		ID       json.RawMessage
		Roomlist []room
	}
	var result struct {
		Homes  []entry `json:"homelist"`
		Shared []entry `json:"share_home_list"`
	}
	if speakerID == "" || json.Unmarshal(raw, &result) != nil {
		return nil, ""
	}
	rooms := map[string]string{}
	speakerMatches := 0
	for _, h := range append(result.Homes, result.Shared...) {
		id, e := numeric(h.ID)
		if e != nil || id != homeID {
			continue
		}
		for _, r := range h.Roomlist {
			if !homeLabel(r.Name) {
				continue
			}
			for _, d := range r.Dids {
				var id string
				if json.Unmarshal(d, &id) != nil {
					id, _ = numeric(d)
				}
				if id == "" || len(id) > 64 {
					continue
				}
				if id == speakerID {
					speakerMatches++
				}
				if old, ok := rooms[id]; ok && old != r.Name {
					rooms[id] = ""
				} else {
					rooms[id] = r.Name
				}
			}
		}
	}
	if speakerMatches != 1 {
		return nil, ""
	}
	return rooms, rooms[speakerID]
}

func speakerID() string {
	b, e := readPrivateDeviceInfo()
	if e != nil {
		return ""
	}
	for _, line := range strings.Split(string(b), "\n") {
		fields := strings.FieldsFunc(line, func(r rune) bool {
			return r == '=' || r == ':' || r == ' ' || r == '	' || r == '\r'
		})
		if len(fields) == 2 && fields[0] == "miio_did" {
			id, _ := numeric(json.RawMessage(strings.Trim(fields[1], "\"'")))
			return id
		}
	}
	return ""
}

func readPrivateDeviceInfo() ([]byte, error) {
	f, e := os.Open("/data/etc/device.info")
	if e != nil {
		return nil, e
	}
	defer f.Close()
	return bounded(f, 4096)
}

func catalog(ctx context.Context, c *cloud, a auth, normalizer string) error {
	chosen, e := choose(a)
	if e != nil {
		return e
	}
	homes, raw, e := c.homes(ctx, a)
	if e != nil {
		return e
	}
	actual := false
	for _, h := range homes {
		if h.ID == chosen.ID && h.Owner == chosen.Owner {
			actual = true
		}
	}
	if !actual {
		return errNoHome
	}
	type page struct {
		Home  string `json:"home_id"`
		Start string `json:"start_did"`
		Reply reply  `json:"reply"`
	}
	type snapshot struct {
		Home  string `json:"home_id"`
		Homes reply  `json:"homes"`
		Pages []page `json:"pages"`
	}
	zero := 0
	out := snapshot{Home: chosen.ID, Homes: reply{Code: &zero, Result: raw}}
	seen := map[string]bool{}
	types := map[string]string{}
	cursor := ""
	total := 0
	pagesBytes := len(raw)
	for i := 0; i < 16; i++ {
		if seen[cursor] {
			return errReply
		}
		seen[cursor] = true
		p, e := c.mi(ctx, a, "/home/home_device_list", map[string]any{"home_id": json.Number(chosen.ID), "home_owner": json.Number(chosen.Owner), "start_did": cursor, "limit": 40, "get_split_device": true, "support_smart_home": true, "get_cariot_device": true, "get_third_device": true})
		if e != nil {
			return e
		}
		type device struct {
			DID    json.RawMessage `json:"did"`
			Name   string          `json:"name"`
			Online *bool           `json:"isOnline,omitempty"`
		}
		var r struct {
			Rows []device `json:"device_info"`
			More *bool    `json:"has_more"`
			Next string   `json:"max_did"`
		}
		if json.Unmarshal(p, &r) != nil || r.More == nil || r.Rows == nil {
			return errReply
		}
		var modelRows struct {
			Rows []struct {
				DID  json.RawMessage `json:"did"`
				Type string          `json:"spec_type"`
			} `json:"device_info"`
		}
		if json.Unmarshal(p, &modelRows) == nil {
			for _, d := range modelRows.Rows {
				id := string(d.DID)
				if strings.HasPrefix(id, "\"") && json.Unmarshal(d.DID, &id) != nil {
					continue
				}
				if d.Type != "" {
					types[id] = d.Type
				}
			}
		}
		total += len(r.Rows)
		if total > 256 {
			return errReply
		}
		// Keep only fields needed by the local normalizer; do not copy a
		// returned access token, IP, MAC or capability blob out of this stage.
		clean, e := json.Marshal(r)
		if e != nil {
			return errReply
		}
		pagesBytes += len(clean)
		if pagesBytes >= maxReply-4096 {
			return errReply
		}
		out.Pages = append(out.Pages, page{Home: chosen.ID, Start: cursor, Reply: reply{Code: &zero, Result: clean}})
		if !*r.More {
			b, e := json.Marshal(out)
			if e != nil || len(b) > maxReply {
				return errReply
			}
			cmd := exec.CommandContext(ctx, normalizer, "normalize-private")
			cmd.Stdin = bytes.NewReader(b)
			rows, e := cmd.Output()
			if e != nil {
				return e
			}
			scenes, e := c.manualScenes(ctx, a, chosen)
			if e != nil {
				return e
			}
			if total+len(scenes) > 256 {
				return errReply
			}
			rooms, current := roomMembership(raw, chosen.ID, speakerID())
			return writeCatalogWithRoutes(ctx, a, chosen, rows, types, scenes, rooms, current)
		}
		if r.Next == "" || len(r.Next) > 64 {
			return errReply
		}
		cursor = r.Next
	}
	return errReply
}

const sceneService = "/appgateway/miot/appsceneservice/AppSceneService/"

type manualScene struct {
	ID   string
	Name string
}

func (c *cloud) manualScenes(ctx context.Context, a auth, h home) ([]manualScene, error) {
	raw, e := c.mi(ctx, a, sceneService+"GetSimpleSceneList", map[string]any{
		"app_version": 12, "get_type": 2, "home_id": h.ID, "owner_uid": json.Number(h.Owner),
	})
	if e != nil {
		return nil, e
	}
	var result struct {
		Rows []struct {
			ID   json.RawMessage `json:"scene_id"`
			Name string          `json:"name"`
		} `json:"manual_scene_info_list"`
	}
	if json.Unmarshal(raw, &result) != nil || len(result.Rows) > 256 {
		return nil, errReply
	}
	list := make([]manualScene, 0, len(result.Rows))
	ids := make(map[string]bool, len(result.Rows))
	for _, row := range result.Rows {
		id, e := numeric(row.ID)
		if e != nil || !homeLabel(row.Name) || ids[id] {
			return nil, errReply
		}
		ids[id] = true
		list = append(list, manualScene{id, row.Name})
	}
	return list, nil
}

func sceneResult(code int, status, detail string) {
	event(map[string]any{"code": code, "status": status, "message": detail})
}

func runManualScene(ctx context.Context, c *cloud, a auth, name string) {
	h, e := choose(a)
	if e != nil || !homeLabel(name) {
		sceneResult(1, "unavailable", "没有可用的米家家庭或情景。")
		return
	}
	scenes, e := c.manualScenes(ctx, a, h)
	if e != nil {
		sceneResult(1, "unavailable", "无法读取当前家庭的手动情景，没有执行。")
		return
	}
	id := ""
	for _, s := range scenes {
		if s.Name != name {
			continue
		}
		if id != "" {
			sceneResult(1, "ambiguous", "当前家庭有同名情景，没有执行。请在米家区分名称。")
			return
		}
		id = s.ID
	}
	if id == "" {
		sceneResult(1, "unknown", "当前家庭没有这个手动情景。请更新米家清单。")
		return
	}
	result, e := c.mi(ctx, a, sceneService+"NewRunScene", map[string]any{
		"scene_id": id, "scene_type": 2, "phone_id": "null",
		"home_id": h.ID, "owner_uid": json.Number(h.Owner),
	})
	if e != nil {
		var rejected providerStatus
		if errors.As(e, &rejected) && rejected.stage == "API" {
			sceneResult(1, "failed", "米家未受理该情景。")
		} else {
			sceneResult(1, "unconfirmed", "未收到情景执行回执，不会自动重试。")
		}
		return
	}
	if string(bytes.TrimSpace(result)) != "true" {
		sceneResult(1, "unconfirmed", "米家未确认受理情景，不会自动重试。")
		return
	}
	sceneResult(0, "accepted", "米家已受理情景，未回传其中设备的实际状态。请只说明情景指令已受理。")
}

func main() {
	if len(os.Args) < 2 || (len(os.Args) > 3 && !((os.Args[1] == "run-device" && len(os.Args) == 5) ||
		(os.Args[1] == "room-options" && len(os.Args) == 4))) {
		os.Exit(2)
	}
	mode := os.Args[1]
	if mode == "probe" {
		ctx, stop := context.WithTimeout(context.Background(), 15*time.Second)
		defer stop()
		_, _, png, e := newCloud().issue(ctx)
		if e != nil {
			os.Exit(1)
		}
		fmt.Println(len(png))
		return
	}
	l, e := lockState(stateDir)
	if e != nil {
		if mode == "run-scene" || mode == "run-device" {
			sceneResult(1, "unavailable", "米家正在同步或不可用，没有执行。")
			return
		} else if mode != "catalog" {
			message("米家同步正在进行或存储不可用。")
		}
		os.Exit(1)
	}
	defer l.Close()
	c := newCloud()
	switch mode {
	case "room-options":
		if len(os.Args) != 4 {
			os.Exit(2)
		}
		a, e := readAuth(stateDir)
		if e != nil || reportRoomOptions(a, os.Args[2], os.Args[3]) != nil {
			os.Exit(1)
		}
	case "run-device":
		if len(os.Args) != 5 {
			os.Exit(2)
		}
		a, e := readAuth(stateDir)
		if e != nil {
			sceneResult(1, "unavailable", "米家授权不可用，请更新设备。 ")
			return
		}
		ctx, stop := context.WithTimeout(context.Background(), 3400*time.Millisecond)
		defer stop()
		runDevice(ctx, c, a, os.Args[2], os.Args[3], os.Args[4])
	case "run-scene":
		if len(os.Args) != 3 {
			os.Exit(2)
		}
		a, e := readAuth(stateDir)
		if e != nil {
			sceneResult(1, "unavailable", "米家授权不可用，情景未执行。")
			return
		}
		ctx, stop := context.WithTimeout(context.Background(), 3700*time.Millisecond)
		defer stop()
		runManualScene(ctx, c, a, os.Args[2])
	case "login":
		ctx, stop := context.WithTimeout(context.Background(), 16*time.Second)
		q, device, png, e := c.issue(ctx)
		stop()
		if e != nil {
			message("无法获取米家二维码，请重试。")
			os.Exit(1)
		}
		event(map[string]string{"message": "请用米家 App 扫码，并在手机上确认。", "qr": b64.EncodeToString(png)})
		ctx, stop = context.WithTimeout(context.Background(), 125*time.Second)
		a, e := c.finish(ctx, q, device)
		stop()
		if e != nil {
			message(e.Error())
			os.Exit(1)
		}
		ctx, stop = context.WithTimeout(context.Background(), 12*time.Second)
		a, e = loadHomeChoices(ctx, c, a)
		stop()
		if e != nil {
			detail := homeReadError(e)
			if errors.Is(e, errAuth) {
				message("手机已确认，但家庭接口未接受此授权。" + detail)
				os.Exit(1)
			}
			if _, previous := readAuth(stateDir); previous == nil {
				message(detail + "原有账号仍保留，未切换。")
				os.Exit(1)
			}
			if writeAuth(stateDir, a) != nil {
				message(detail + "无法保存待同步会话。")
				os.Exit(1)
			}
			reportHomes(a, detail+"扫码授权已暂存，点击更新米家设备重试，无需再扫码。")
			return
		}
		if writeAuth(stateDir, a) != nil {
			message("无法保存米家会话。")
			os.Exit(1)
		}
		reportHomeSetup(a)
	case "status":
		a, e := readAuth(stateDir)
		if e != nil {
			reportHomes(auth{}, "尚未登录米家，手动设备仍可使用。")
			return
		}
		if a.Homes == nil {
			reportHomes(a, "扫码授权已暂存。请点击更新米家设备读取家庭。")
		} else if len(a.Homes) == 0 {
			reportHomes(a, "米家已登录，但该账号没有可用家庭。")
		} else if _, e = choose(a); e != nil {
			reportHomes(a, "米家已保存会话，请选择家庭。")
		} else {
			reportHomes(a, "米家已保存会话。可更新清单，或单独配置手动设备。")
		}
	case "sync-homes":
		a, e := readAuth(stateDir)
		if e != nil {
			message("尚未登录米家，请先扫码。")
			os.Exit(3)
		}
		if len(a.Homes) == 0 {
			ctx, stop := context.WithTimeout(context.Background(), 12*time.Second)
			a, e = loadHomeChoices(ctx, c, a)
			stop()
			if e != nil {
				message(homeReadError(e))
				os.Exit(1)
			}
			if writeAuth(stateDir, a) != nil {
				message("已读到家庭，但无法保存，请重试。")
				os.Exit(1)
			}
		}
		reportHomeSetup(a)
	case "selected":
		a, e := readAuth(stateDir)
		if e != nil {
			os.Exit(3)
		}
		if _, e = choose(a); e != nil {
			os.Exit(4)
		}
	case "choose":
		if len(os.Args) != 3 {
			os.Exit(2)
		}
		a, e := readAuth(stateDir)
		if e != nil {
			message("请先登录米家。")
			os.Exit(1)
		}
		a.Selected = os.Args[2]
		if _, e = choose(a); e != nil || writeAuth(stateDir, a) != nil {
			message("未保存家庭，请重新选择。")
			os.Exit(1)
		}
		reportHomes(a, "家庭已保存，正在读取设备。")
	case "logout":
		if forgetCatalog() != nil {
			message("无法清除当前家庭清单，请重试。")
			os.Exit(1)
		}
		if e := os.Remove(filepath.Join(stateDir, "auth.json")); e != nil && !errors.Is(e, os.ErrNotExist) {
			message("无法退出米家账号。")
			os.Exit(1)
		}
		reportHomes(auth{}, "已退出米家，手动设备仍可使用。")
	case "catalog":
		if len(os.Args) != 3 {
			os.Exit(2)
		}
		a, e := readAuth(stateDir)
		if e != nil {
			os.Exit(3)
		}
		ctx, stop := context.WithTimeout(context.Background(), 25*time.Second)
		e = catalog(ctx, c, a, os.Args[2])
		stop()
		switch {
		case errors.Is(e, errAuth):
			os.Exit(3)
		case errors.Is(e, errNoHome):
			os.Exit(4)
		case e != nil:
			os.Exit(1)
		}
	default:
		os.Exit(2)
	}
}
