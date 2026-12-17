// SPDX-License-Identifier: AGPL-3.0-only
package main

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"net/http"
	"net/http/cookiejar"
	"net/http/httptest"
	"net/url"
	"reflect"
	"strings"
	"sync/atomic"
	"testing"
)

func TestRoomOptionsUseMembershipAndCapabilities(t *testing.T) {
	raw := []byte("{\"homelist\":[{\"id\":17,\"roomlist\":[{\"name\":\"客厅\",\"dids\":[91,\"91-group\",92]},{\"name\":\"卧室\",\"dids\":[93]}]}]}")
	rooms, current := roomMembership(raw, "17", "91")
	if current != "客厅" || rooms["91-group"] != current || rooms["93"] != "卧室" {
		t.Fatalf("wrong room membership: %q, %+v", current, rooms)
	}
	if _, unknown := roomMembership(raw, "17", "99"); unknown != "" {
		t.Fatal("unregistered speaker was assigned a room")
	}
	s := routeSnapshot{SpeakerRoom: current, Rooms: map[string]string{
		"客厅洞灯": current, "客厅大灯": current, "卧室灯": "卧室", "客厅风扇": current,
	}}
	cat := []byte("LX06-HOME-1\n客厅洞灯	on,off	-	-	online\n客厅大灯	on,off,brightness	-	-	online\n卧室灯	on,off,brightness	-	-	online\n客厅风扇	on,off	-	-	online\n")
	if got := roomOptions(s, cat, "brightness", "灯"); !reflect.DeepEqual(got, []string{"客厅大灯"}) {
		t.Fatalf("wrong room and action candidates: %v", got)
	}
}

func TestPropertyNumberPreservesMIoTWireType(t *testing.T) {
	for _, tc := range []struct {
		prop assignment
		v    float64
		want string
	}{
		{assignment{Format: "float", Step: 1}, 26, "26.0"},
		{assignment{Step: .5}, 26, "26.0"},
		{assignment{Format: "float", Step: .5}, 26.5, "26.5"},
		{assignment{Format: "uint8", Step: 1}, 26, "26"},
	} {
		if got := string(propertyNumber(tc.prop, tc.v)); got != tc.want {
			t.Errorf("propertyNumber(%+v, %v) = %s, want %s", tc.prop, tc.v, got, tc.want)
		}
	}
}

func TestCurtainStatusUsesPublishedReadOnlyState(t *testing.T) {
	var spec deviceSpec
	if err := json.Unmarshal([]byte(`{
      "type":"urn:miot-spec-v2:device:curtain:0000A00C:test:1",
      "services":[{"iid":2,"type":"urn:miot-spec-v2:service:curtain:00007820:test:1","properties":[
        {"iid":1,"type":"urn:miot-spec-v2:property:motor-control:00000072:test:1","format":"uint8","access":["write"]},
        {"iid":2,"type":"urn:miot-spec-v2:property:status:0000006E:test:1","format":"uint8","access":["read"],"value-list":[
          {"value":0,"description":"Closed"},{"value":1,"description":"Opening"},
          {"value":2,"description":"Opened"},{"value":3,"description":"Closing"}
        ]}
      ]}]
    }`), &spec); err != nil {
		t.Fatal(err)
	}
	status, ok := specActions(spec)["query_status"]
	if !ok || status.Status != "enum" || status.SIID != 2 || status.PIID != 2 {
		t.Fatalf("curtain status route missing or wrong: %+v", status)
	}
	for raw, want := range map[string]string{"0": "已关闭", "1": "正在打开", "2": "已打开", "3": "正在关闭"} {
		if got := statusMessage(status, json.RawMessage(raw)); got != want {
			t.Errorf("status %s = %q, want %q", raw, got, want)
		}
	}
	position := assignment{Status: "position"}
	if got := statusMessage(position, json.RawMessage("0")); got != "已关闭" {
		t.Fatalf("closed position = %q", got)
	}
	if got := statusMessage(position, json.RawMessage("100")); got != "已打开" {
		t.Fatalf("open position = %q", got)
	}
}

func TestHomeChoicesRecoverFromTemporaryFailure(t *testing.T) {
	a := auth{UID: "42", CloudUID: "test-user", Token: "fresh-token", Secret: b64.EncodeToString(make([]byte, 16)), Device: "test-device"}
	var requests atomic.Int32
	s := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.Method != "POST" || r.URL.Path != "/app/v2/homeroom/gethome_merged" ||
			strings.Count(r.Header.Get("Cookie"), "serviceToken=") != 1 || !strings.Contains(r.Header.Get("Cookie"), "serviceToken=fresh-token") {
			t.Error("signed list request used the wrong path or duplicate session cookie")
		}
		if err := r.ParseForm(); err != nil {
			t.Error(err)
		}
		nonce, _ := b64.DecodeString(r.Form.Get("_nonce"))
		key, _ := signedNonce(a.Secret, nonce)
		cipher, _ := b64.DecodeString(r.Form.Get("data"))
		if !strings.Contains(string(wireCrypt(key, cipher)), "\"fetch_cariot\":true") {
			t.Error("missing provider list option")
		}
		switch requests.Add(1) {
		case 1:
			w.WriteHeader(http.StatusServiceUnavailable)
		case 2:
			fmt.Fprint(w, "{\"result\":{\"homelist\":[{\"id\":17,\"uid\":42,\"name\":\"测试家庭\"}]}}")
		default:
			fmt.Fprint(w, "{\"code\":-6,\"message\":\"not safe to publish this payload\"}")
		}
	}))
	defer s.Close()
	jar, _ := cookiejar.New(nil)
	u, _ := url.Parse(s.URL)
	jar.SetCookies(u, []*http.Cookie{{Name: "serviceToken", Value: "stale-token"}})
	c := &cloud{client: s.Client(), base: s.URL + "/app"}
	c.client.Jar = jar
	ctx := context.Background()
	pending, err := loadHomeChoices(ctx, c, a)
	if err == nil || !strings.Contains(homeReadError(err), "HTTP 503") || pending.Homes != nil {
		t.Fatalf("transient failure did not keep an unsynchronized state: %v", err)
	}
	dir := t.TempDir()
	if err := writeAuth(dir, pending); err != nil {
		t.Fatal(err)
	}
	pending, err = readAuth(dir)
	if err != nil || pending.Homes != nil || pending.Token != a.Token {
		t.Fatal("pending state did not round-trip")
	}
	loaded, err := loadHomeChoices(ctx, c, pending)
	h, chosen := choose(loaded)
	if err != nil || chosen != nil || h.ID != "17" || h.Name != "测试家庭" {
		t.Fatalf("retry did not restore the selected home: %v", err)
	}
	_, err = loadHomeChoices(ctx, c, pending)
	if !errors.Is(err, errAuth) || strings.Contains(homeReadError(err), "not safe") {
		t.Fatal("explicit authorization failure was not classified or exposed response text")
	}
}
