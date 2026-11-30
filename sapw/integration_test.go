package main

import (
	"context"
	"io"
	"net"
	"net/http"
	"net/http/httptest"
	"net/url"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"testing"
)

// net.Pipe mantém o parser HTTP real em ambientes sem bind TCP.
type pipeListener struct {
	incoming chan net.Conn
	closed   chan struct{}
	once     sync.Once
}

func (p *pipeListener) Accept() (net.Conn, error) {
	select {
	case c := <-p.incoming:
		return c, nil
	case <-p.closed:
		return nil, net.ErrClosed
	}
}
func (p *pipeListener) Close() error   { p.once.Do(func() { close(p.closed) }); return nil }
func (p *pipeListener) Addr() net.Addr { return &net.TCPAddr{} }
func TestWireReplayDelivery(t *testing.T) {
	dir := t.TempDir()
	var c Contract
	if err := load("contracts.json", &c); err != nil {
		t.Fatal(err)
	}
	e, err := openEngine(c, filepath.Join(dir, "state.json"), 0)
	if err != nil {
		t.Fatal(err)
	}
	trace, err := os.Create(filepath.Join(dir, "trace.jsonl"))
	if err != nil {
		t.Fatal(err)
	}
	defer trace.Close()
	inspector := Inspector{E: e, File: trace, Profile: Profile{Method: "POST", Path: c.Collection, Every: 2, Status: 503}}
	var lock sync.Mutex
	seen := map[string]int{}
	attempts := 0
	mux := http.NewServeMux()
	mux.Handle("/odata/", &inspector)
	mux.HandleFunc("/events", func(w http.ResponseWriter, r *http.Request) {
		lock.Lock()
		defer lock.Unlock()
		attempts++
		if attempts == 1 {
			w.WriteHeader(503)
			return
		}
		seen[r.Header.Get("X-Event-ID")]++
		w.WriteHeader(204)
	})
	l := &pipeListener{incoming: make(chan net.Conn), closed: make(chan struct{})}
	server := http.Server{Handler: mux}
	go server.Serve(l)
	defer server.Close()
	tr := &http.Transport{DialContext: func(ctx context.Context, network, addr string) (net.Conn, error) {
		a, b := net.Pipe()
		select {
		case l.incoming <- a:
			return b, nil
		case <-ctx.Done():
			a.Close()
			b.Close()
			return nil, ctx.Err()
		}
	}}
	old := http.DefaultTransport
	http.DefaultTransport = tr
	defer func() { tr.CloseIdleConnections(); http.DefaultTransport = old }()
	for _, status := range []int{201, 503, 201} {
		resp, err := http.Post("http://127.0.0.1:8080"+c.Collection, "application/json", strings.NewReader(`{"Quantity":2}`))
		if err != nil {
			t.Fatal(err)
		}
		io.Copy(io.Discard, resp.Body)
		resp.Body.Close()
		if resp.StatusCode != status {
			t.Fatal(resp.StatusCode)
		}
	}
	out, err := os.CreateTemp(dir, "proxy")
	if err != nil {
		t.Fatal(err)
	}
	defer out.Close()
	proxy := proxyHandler(&url.URL{Scheme: "http", Host: "127.0.0.1:8080"}, out, tr)
	rec := httptest.NewRecorder()
	proxy.ServeHTTP(rec, httptest.NewRequest("GET", "/odata/Orders(2)", nil))
	if rec.Code != 200 || rec.Header().Get("X-Correlation-ID") == "" {
		t.Fatalf("proxy: %d", rec.Code)
	}
	for j := 0; j < 2; j++ {
		if err := deliver(dir, 9010, true); err != nil {
			t.Fatal(err)
		}
	}
	lock.Lock()
	ok := attempts == 5 && seen["1"] == 2 && seen["2"] == 2
	lock.Unlock()
	if !ok {
		t.Fatal("tentativas ou duplicatas divergentes")
	}
	args := os.Args
	defer func() { os.Args = args }()
	os.Args = []string{"sapw", "replay", "-dir", dir}
	if err := run(); err != nil {
		t.Fatal(err)
	}
}
