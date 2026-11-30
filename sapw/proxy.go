package main

import (
	"encoding/json"
	"fmt"
	"net"
	"net/http"
	"net/http/httputil"
	"net/url"
	"os"
	"time"
)

// O alvo é escolhido no início do processo. Cada cliente usa o mesmo destino.
func serveProxy(port, upstream int, logPath string) error {
	if port == upstream || upstream < 1 || upstream > 65535 {
		return fmt.Errorf("porta de destino inválida")
	}
	target := &url.URL{Scheme: "http", Host: fmt.Sprintf("127.0.0.1:%d", upstream)}
	out, err := os.OpenFile(logPath, os.O_CREATE|os.O_APPEND|os.O_WRONLY, 0600)
	if err != nil {
		return err
	}
	defer out.Close()
	handler := proxyHandler(target, out, &http.Transport{Proxy: nil, ResponseHeaderTimeout: 5 * time.Second})
	l, err := net.Listen("tcp4", fmt.Sprintf("127.0.0.1:%d", port))
	if err != nil {
		return err
	}
	fmt.Println(l.Addr())
	server := &http.Server{Handler: handler, ReadTimeout: 5 * time.Second, WriteTimeout: 10 * time.Second, IdleTimeout: 15 * time.Second}
	return server.Serve(l)
}

func proxyHandler(target *url.URL, out *os.File, transport http.RoundTripper) http.Handler {
	proxy := &httputil.ReverseProxy{Rewrite: func(r *httputil.ProxyRequest) { r.SetURL(target); r.Out.Host = target.Host }, Transport: transport}
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.Method == "CONNECT" || r.URL.IsAbs() || r.Header.Get("Upgrade") != "" {
			http.Error(w, "unsupported transport", 400)
			return
		}
		start := time.Now()
		rec := &statusWriter{ResponseWriter: w, status: 200}
		proxy.ServeHTTP(rec, r)
		if err := json.NewEncoder(out).Encode(map[string]any{"at": start.UTC(), "status": rec.status, "elapsed_us": time.Since(start).Microseconds()}); err != nil {
			fmt.Fprintln(os.Stderr, "falha no trace do proxy")
		}
	})
}

type statusWriter struct {
	http.ResponseWriter
	status int
}

func (w *statusWriter) WriteHeader(status int) {
	w.status = status
	w.ResponseWriter.WriteHeader(status)
}
