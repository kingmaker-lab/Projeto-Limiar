package main

import (
	"bytes"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"os"
	"path/filepath"
	"strconv"
	"strings"
	"time"
)

// O cursor só avança após confirmação. O receptor deduplica pelo ID do evento.
func deliver(dir string, port int, duplicate bool) error {
	if port < 1 || port > 65535 {
		return fmt.Errorf("porta inválida")
	}
	var state State
	if err := load(filepath.Join(dir, "state.json"), &state); err != nil {
		return err
	}
	cursor := filepath.Join(dir, fmt.Sprintf("delivered-%d", port))
	last := 0
	raw, err := os.ReadFile(cursor)
	if err == nil {
		last, err = strconv.Atoi(strings.TrimSpace(string(raw)))
	}
	if err != nil && !os.IsNotExist(err) {
		return err
	}
	client := http.Client{Timeout: 2 * time.Second, CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }}
	for _, event := range state.Events {
		if event.ID <= last {
			continue
		}
		data, err := json.Marshal(event)
		if err != nil {
			return err
		}
		copies := 1
		if duplicate {
			copies = 2
		}
		for j := 0; j < copies; j++ {
			accepted := false
			for attempt := 0; attempt < 3; attempt++ {
				req, err := http.NewRequest("POST", fmt.Sprintf("http://127.0.0.1:%d/events", port), bytes.NewReader(data))
				if err != nil {
					return err
				}
				req.Header.Set("Content-Type", "application/json")
				req.Header.Set("X-Event-ID", strconv.Itoa(event.ID))
				resp, err := client.Do(req)
				if err == nil {
					io.Copy(io.Discard, io.LimitReader(resp.Body, 4096))
					resp.Body.Close()
					if resp.StatusCode >= 200 && resp.StatusCode < 300 {
						accepted = true
						break
					}
					if resp.StatusCode != 429 && resp.StatusCode != 503 {
						return fmt.Errorf("evento %d: HTTP %d", event.ID, resp.StatusCode)
					}
				}
				if attempt < 2 {
					time.Sleep((50 * time.Millisecond) << attempt)
				}
			}
			if !accepted {
				return fmt.Errorf("evento %d sem confirmação", event.ID)
			}
		}
		f, err := os.CreateTemp(dir, ".cursor-")
		if err != nil {
			return err
		}
		_, err = fmt.Fprint(f, event.ID)
		closeErr := f.Close()
		if err == nil {
			err = closeErr
		}
		if err == nil {
			err = os.Rename(f.Name(), cursor)
		}
		if err != nil {
			os.Remove(f.Name())
			return err
		}
	}
	return nil
}
