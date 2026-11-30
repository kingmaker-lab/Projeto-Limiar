package main

import (
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"net/url"
	"os"
	"regexp"
	"strconv"
	"strings"
	"sync"
	"time"
)

type Profile struct {
	Method  string
	Path    string
	Every   int
	Status  int
	DelayMS int
}
type Capture struct {
	KeyDigest                string `json:",omitempty"`
	Method, Path, Query, Tag string
	Fields                   map[string]json.RawMessage
}

func digest(data []byte) string { return fmt.Sprintf("%x", sha256.Sum256(data)) }

func fingerprint(r Reply) string {
	data, err := json.Marshal(r)
	if err != nil {
		panic(err)
	}
	return fmt.Sprintf("%x", sha256.Sum256(data))
}

type Trace struct {
	ResponseSHA256 string
	At             time.Time
	Correlation    string
	Status         int
	Verdict        string
	Micros         int64
	Bytes          int
	Fault          int
	Request        *Capture
}
type Inspector struct {
	E       *Engine
	Profile Profile
	File    *os.File
	mu      sync.Mutex
	count   int
	serial  sync.Mutex
}

func (i *Inspector) inject(r *http.Request) (int, int) {
	p := i.Profile
	if p.Every == 0 || p.Method != r.Method || p.Path != r.URL.Path {
		return 0, 0
	}
	i.mu.Lock()
	defer i.mu.Unlock()
	i.count++
	if i.count%p.Every == 0 {
		return p.Status, p.DelayMS
	}
	return 0, 0
}

var tagPattern = regexp.MustCompile(`^"[0-9]{1,9}"$`)

func (i *Inspector) capture(r *http.Request, q url.Values, fields map[string]json.RawMessage) *Capture {
	c := i.E.contract
	base := c.Collection
	path := r.URL.Path
	if path != base && path != "/events" {
		if !strings.HasPrefix(path, base+"(") || !strings.HasSuffix(path, ")") {
			return nil
		}
		if _, err := strconv.ParseUint(path[len(base)+1:len(path)-1], 10, 31); err != nil {
			return nil
		}
	}
	switch r.Method {
	case "GET", "POST", "PATCH", "DELETE":
	default:
		return nil
	}
	tag := r.Header.Get("If-Match")
	if tag != "" && !tagPattern.MatchString(tag) {
		return nil
	}
	if len(q) > 0 && listOrders(State{}, c, q).Status != 200 {
		return nil
	}
	for k, v := range fields {
		switch k {
		case "Quantity":
			var n int
			if json.Unmarshal(v, &n) != nil || n < 1 || n > c.MaxQuantity {
				return nil
			}
		case "Status":
			valid := false
			for _, s := range c.Statuses {
				if string(v) == strconv.Quote(s) {
					valid = true
				}
			}
			if !valid {
				return nil
			}
		default:
			return nil
		}
	}
	return &Capture{Method: r.Method, Path: path, Query: q.Encode(), Tag: tag, Fields: fields}
}
func (i *Inspector) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	// Serialize capture and commit order so a trace can be replayed sequentially.
	i.serial.Lock()
	defer i.serial.Unlock()
	start := time.Now()
	token := make([]byte, 12)
	if _, err := rand.Read(token); err != nil {
		http.Error(w, "correlation unavailable", 500)
		return
	}
	cid := hex.EncodeToString(token)
	w.Header().Set("X-Correlation-ID", cid)
	w.Header().Set("Content-Type", "application/json")
	raw, err := io.ReadAll(http.MaxBytesReader(w, r.Body, 8192))
	var fields map[string]json.RawMessage
	var answer Reply
	var capture *Capture
	fault := 0
	q, queryErr := url.ParseQuery(r.URL.RawQuery)
	keys := r.Header.Values("Idempotency-Key")
	keyDigest := ""
	if len(keys) == 1 {
		keyDigest = digest([]byte(keys[0]))
	}
	switch {
	case len(keys) > 0 && (len(keys) != 1 || len(keys[0]) == 0 || len(keys[0]) > 128 || (r.Method != "POST" && r.Method != "PATCH" && r.Method != "DELETE")):
		answer = fail(400, "invalid_idempotency_key")
	case err != nil:
		answer = fail(413, "body_too_large")
	case queryErr != nil:
		answer = fail(400, "invalid_query")
	case len(raw) > 0 && (json.Unmarshal(raw, &fields) != nil || fields == nil):
		answer = fail(400, "invalid_object")
	case len(raw) > 0 && r.Method != "POST" && r.Method != "PATCH":
		answer = fail(400, "unexpected_body")
	default:
		capture = i.capture(r, q, fields)
		if capture != nil {
			capture.KeyDigest = keyDigest
		}
		var delay int
		fault, delay = i.inject(r)
		time.Sleep(time.Duration(delay) * time.Millisecond)
		if fault != 0 {
			answer = fail(fault, "injected_failure")
			w.Header().Set("Retry-After", "1")
		} else {
			answer = i.E.dispatch(r.Method, r.URL.Path, q, fields, r.Header.Get("If-Match"), keyDigest)
		}
	}
	verdict := "ok"
	if answer.Status >= 400 {
		verdict = answer.Body.(map[string]any)["error"].(map[string]string)["code"]
	}
	trace := Trace{fingerprint(answer), start.UTC(), cid, answer.Status, verdict, time.Since(start).Microseconds(), len(raw), fault, capture}
	if err := json.NewEncoder(i.File).Encode(trace); err != nil {
		fmt.Fprintln(os.Stderr, "falha ao gravar trace")
	}
	if answer.Tag != "" {
		w.Header().Set("ETag", answer.Tag)
	}
	w.WriteHeader(answer.Status)
	if answer.Status != 204 {
		json.NewEncoder(w).Encode(answer.Body)
	}
}
