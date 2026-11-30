package main

import (
	"encoding/json"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func TestRetryAfterLostResponse(t *testing.T) {
	dir := t.TempDir()
	file := filepath.Join(dir, "state.json")
	trace, err := os.CreateTemp(dir, "trace")
	if err != nil {
		t.Fatal(err)
	}
	defer trace.Close()
	contract := Contract{"/orders", []string{"New", "Confirmed"}, 100}
	open := func() *Inspector {
		e, err := openEngine(contract, file, 0)
		if err != nil {
			t.Fatal(err)
		}
		return &Inspector{E: e, File: trace}
	}
	i := open()
	request := func(body string) *httptest.ResponseRecorder {
		r := httptest.NewRequest("POST", "/orders", strings.NewReader(body))
		r.Header.Set("Idempotency-Key", "private-request-key")
		w := httptest.NewRecorder()
		i.ServeHTTP(w, r)
		return w
	}
	first := request(`{"Quantity":2}`)
	i = open()
	retry := request(`{"Quantity":2}`)
	if first.Code != 201 || retry.Code != 201 || first.Body.String() != retry.Body.String() || first.Header().Get("ETag") != retry.Header().Get("ETag") {
		t.Fatal("retry diverged")
	}
	if request(`{"Quantity":3}`).Code != 409 || len(i.E.state.Events) != 1 || len(i.E.state.Orders) != 1 {
		t.Fatal("duplicate mutation or key conflict")
	}
	buf, err := os.ReadFile(trace.Name())
	if err != nil || strings.Contains(string(buf), "private-request-key") {
		t.Fatal("trace read or redaction failure")
	}
	var tr Trace
	if err := json.Unmarshal([]byte(strings.Split(string(buf), "\n")[0]), &tr); err != nil || tr.Request.KeyDigest == "" {
		t.Fatal("missing replay key")
	}
}
