// Run with go run nas_catalog.go -listen <LAN address>:8787 -catalog catalog.json.
package main

import (
	"bytes"
	"encoding/json"
	"flag"
	"fmt"
	"log"
	"math/rand"
	"net/http"
	"net/url"
	"os"
	"path/filepath"
	"strings"
	"time"
)

type track struct {
	File       string   `json:"file"`
	Title      string   `json:"title"`
	Artist     string   `json:"artist"`
	Album      string   `json:"album"`
	Tags       []string `json:"tags"`
	DurationMS int      `json:"duration_ms"`
	Quality    string   `json:"quality"`
}

func equal(a, b string) bool { return strings.EqualFold(strings.TrimSpace(a), strings.TrimSpace(b)) }

func matches(t track, scope, query, artist string) bool {
	if artist != "" && !equal(t.Artist, artist) {
		return false
	}
	switch scope {
	case "song":
		_, title, _ := strings.Cut(query, "的")
		return equal(t.Title, title)
	case "search":
		return equal(t.Title, query)
	case "artist", "random":
		return true
	case "album":
		_, album, found := strings.Cut(query, "专辑")
		if found {
			query = album
		}
		return equal(t.Album, query)
	case "chart", "theme":
		for _, tag := range t.Tags {
			if equal(tag, query) {
				return true
			}
		}
	}
	return false
}

func main() {
	listen := flag.String("listen", "127.0.0.1:8787", "address on which to serve HTTP")
	base := flag.String("base-url", "http://127.0.0.1:8787", "origin the speaker uses for audio")
	catalog := flag.String("catalog", "catalog.json", "JSON catalog next to the listed audio files")
	flag.Parse()
	origin, err := url.Parse(*base)
	if err != nil || (origin.Scheme != "http" && origin.Scheme != "https") ||
		origin.Host == "" || origin.User != nil || origin.RawQuery != "" || origin.Fragment != "" ||
		(origin.Path != "" && origin.Path != "/") {
		log.Fatal("base-url must be an HTTP(S) origin without credentials")
	}
	data, err := os.ReadFile(*catalog)
	if err != nil {
		log.Fatal(err)
	}
	var tracks []track
	if err = json.Unmarshal(data, &tracks); err != nil {
		log.Fatal(err)
	}
	files := map[string]string{}
	for _, item := range tracks {
		if !strings.EqualFold(filepath.Ext(item.File), ".mp3") || strings.ContainsAny(item.File, `/\`) ||
			item.Title == "" || item.Artist == "" || len(item.Title) > 160 || len(item.Artist) > 160 ||
			item.DurationMS < 5000 || item.DurationMS > 900000 || (item.Quality != "full" && item.Quality != "preview") {
			log.Fatalf("invalid catalog entry for %q", item.File)
		}
		path := filepath.Join(filepath.Dir(*catalog), item.File)
		if info, statErr := os.Lstat(path); statErr != nil || !info.Mode().IsRegular() {
			log.Fatalf("missing regular audio file %q", item.File)
		}
		files[item.File] = path
	}
	mux := http.NewServeMux()
	mux.HandleFunc("GET /audio/{name}", func(w http.ResponseWriter, r *http.Request) {
		path, ok := files[r.PathValue("name")]
		if !ok {
			http.NotFound(w, r)
			return
		}
		w.Header().Set("Content-Type", "audio/mpeg")
		http.ServeFile(w, r, path)
	})
	mux.HandleFunc("GET /catalog", func(w http.ResponseWriter, r *http.Request) {
		params := r.URL.Query()
		scope, query, artist := params.Get("scope"), params.Get("query"), params.Get("artist")
		switch scope {
		case "song", "search", "artist", "album", "chart", "theme", "random":
		default:
			http.Error(w, "unknown scope", http.StatusBadRequest)
			return
		}
		order := make([]int, len(tracks))
		for i := range order {
			order[i] = i
		}
		if scope == "random" {
			rand.Shuffle(len(order), func(i, j int) { order[i], order[j] = order[j], order[i] })
		}
		var body bytes.Buffer
		count := 0
		for _, i := range order {
			item := tracks[i]
			if !matches(item, scope, query, artist) {
				continue
			}
			address := origin.JoinPath("audio", item.File)
			row, _ := json.Marshal(map[string]any{"url": address.String(), "title": item.Title,
				"artist": item.Artist, "duration_ms": item.DurationMS, "quality": item.Quality})
			if body.Len()+len(row)+1 > 16384 {
				break
			}
			fmt.Fprintln(&body, string(row))
			count++
			if count == 8 {
				break
			}
		}
		w.Header().Set("Content-Type", "application/x-ndjson; charset=utf-8")
		_, _ = w.Write(body.Bytes())
	})
	server := &http.Server{Addr: *listen, Handler: mux, ReadHeaderTimeout: 3 * time.Second,
		WriteTimeout: 15 * time.Second, IdleTimeout: 15 * time.Second}
	log.Printf("NAS catalog listening on %s", *listen)
	log.Fatal(server.ListenAndServe())
}
