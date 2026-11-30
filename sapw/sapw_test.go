package main

import (
	"encoding/json"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func TestOrderFlow(t *testing.T) {
	var c Contract
	if err := load("contracts.json", &c); err != nil {
		t.Fatal(err)
	}
	dir := t.TempDir()
	file := filepath.Join(dir, "state.json")
	e, err := openEngine(c, file, 0)
	if err != nil {
		t.Fatal(err)
	}
	trace, err := os.CreateTemp(dir, "trace")
	if err != nil {
		t.Fatal(err)
	}
	defer trace.Close()
	server := Inspector{E: e, File: trace, Profile: Profile{Method: "POST", Path: c.Collection, Every: 2, Status: 503}}
	call := func(method, path, body, tag string, want int) string {
		t.Helper()
		r := httptest.NewRequest(method, path, strings.NewReader(body))
		r.Header.Set("Authorization", "secret-test-value")
		if tag != "" {
			r.Header.Set("If-Match", tag)
		}
		w := httptest.NewRecorder()
		server.ServeHTTP(w, r)
		if w.Code != want || w.Header().Get("X-Correlation-ID") == "" {
			t.Fatalf("%s %s: %d %s", method, path, w.Code, w.Body.String())
		}
		return w.Body.String()
	}
	call("POST", c.Collection, `{"Quantity":1}`, "", 201)
	call("POST", c.Collection, `{"Quantity":2}`, "", 503)
	call("POST", c.Collection, `{"Quantity":2}`, "", 201)
	path := c.Collection + "(2)"
	call("PATCH", path, `{"Status":"Confirmed"}`, `"1"`, 200)
	call("PATCH", path, `{"Status":"Closed"}`, `"1"`, 412)
	var page struct{ Value []Order }
	if err := json.Unmarshal([]byte(call("GET", c.Collection+"?$filter=Status%20eq%20%27Confirmed%27&$top=1&$orderby=ID%20desc", "", "", 200)), &page); err != nil || len(page.Value) != 1 || page.Value[0].ID != 2 {
		t.Fatal(page, err)
	}
	call("DELETE", path, "", `"2"`, 204)
	call("GET", path, "", "", 404)
	restored, err := openEngine(c, file, 0)
	if err != nil || len(restored.state.Events) != 4 || len(restored.state.Orders) != 1 {
		t.Fatal("snapshot", err)
	}
	call("PATCH", c.Collection+"(1)", `{"private":"secret-test-value"}`, `"1"`, 400)
	raw, err := os.ReadFile(trace.Name())
	if err != nil || strings.Contains(string(raw), "secret-test-value") {
		t.Fatal("redaction", err)
	}
}
