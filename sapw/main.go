package main

import (
	"bufio"
	"encoding/json"
	"errors"
	"flag"
	"fmt"
	"log"
	"net"
	"net/http"
	"net/url"
	"os"
	"path/filepath"
	"time"
)

func load(path string, out any) error {
	b, err := os.ReadFile(path)
	if err != nil {
		return err
	}
	return json.Unmarshal(b, out)
}
func run() error {
	if len(os.Args) < 2 {
		return errors.New("uso: sapw serve|proxy|inspect|replay|deliver [opções]")
	}
	cmd := os.Args[1]
	f := flag.NewFlagSet(cmd, flag.ContinueOnError)
	dir := f.String("dir", "session", "pasta de estado e traces")
	contract := f.String("contract", "contracts.json", "contrato JSON")
	profile := f.String("profile", "", "perfil de falhas JSON")
	duplicate := f.Bool("duplicate", false, "entregar duas vezes cada evento")
	upstream := f.Int("upstream-port", 8080, "porta de destino local do proxy")
	port := f.Int("port", 8080, "porta HTTP em loopback")
	seed := f.Int("seed-count", 0, "quantidade de pedidos sintéticos iniciais")
	only := f.Bool("errors", false, "exibir somente anomalias")
	if err := f.Parse(os.Args[2:]); err != nil {
		return err
	}
	var c Contract
	if err := load(*contract, &c); err != nil {
		return err
	}
	if len(c.Collection) < 2 || c.Collection[0] != '/' || len(c.Statuses) < 2 || c.MaxQuantity < 1 || *seed < 0 || *seed > 10000 {
		return errors.New("contrato ou quantidade inicial inválida")
	}
	path := filepath.Join(*dir, "trace.jsonl")
	switch cmd {
	case "deliver":
		return deliver(*dir, *upstream, *duplicate)
	case "proxy":
		if err := os.MkdirAll(*dir, 0700); err != nil {
			return err
		}
		return serveProxy(*port, *upstream, filepath.Join(*dir, "proxy.jsonl"))
	case "serve":
		if err := os.MkdirAll(*dir, 0700); err != nil {
			return err
		}
		e, err := openEngine(c, filepath.Join(*dir, "state.json"), *seed)
		if err != nil {
			return err
		}
		var p Profile
		if *profile != "" {
			if err := load(*profile, &p); err != nil {
				return err
			}
			if p.Every < 1 || p.DelayMS < 0 || p.DelayMS > 3000 || (p.Status != 429 && p.Status != 503 && p.Status != 0) {
				return errors.New("perfil inválido")
			}
		}
		file, err := os.OpenFile(path, os.O_CREATE|os.O_WRONLY|os.O_APPEND, 0600)
		if err != nil {
			return err
		}
		defer file.Close()
		l, err := net.Listen("tcp4", fmt.Sprintf("127.0.0.1:%d", *port))
		if err != nil {
			return err
		}
		fmt.Println(l.Addr())
		server := http.Server{Handler: &Inspector{E: e, Profile: p, File: file}, ReadTimeout: 5 * time.Second, WriteTimeout: 10 * time.Second, IdleTimeout: 15 * time.Second}
		return server.Serve(l)
	case "inspect", "replay":
		file, err := os.Open(path)
		if err != nil {
			return err
		}
		defer file.Close()
		tmp, err := os.MkdirTemp("", "sapw-replay-")
		if err != nil {
			return err
		}
		defer os.RemoveAll(tmp)
		e, err := openEngine(c, filepath.Join(tmp, "state.json"), *seed)
		if err != nil {
			return err
		}
		scanner := bufio.NewScanner(file)
		count := 0
		for scanner.Scan() {
			var t Trace
			if err := json.Unmarshal(scanner.Bytes(), &t); err != nil {
				return err
			}
			if cmd == "inspect" {
				if !*only || t.Status >= 400 {
					fmt.Printf("%s %s %d %s %dµs\n", t.At.Format(time.RFC3339), t.Correlation, t.Status, t.Verdict, t.Micros)
				}
				continue
			}
			if t.Request == nil {
				return fmt.Errorf("captura redigida %s", t.Correlation)
			}
			r := t.Request
			q, err := url.ParseQuery(r.Query)
			if err != nil {
				return err
			}
			answer := fail(t.Fault, "injected_failure")
			if t.Fault == 0 {
				answer = e.dispatch(r.Method, r.Path, q, r.Fields, r.Tag, r.KeyDigest)
			}
			if answer.Status != t.Status || fingerprint(answer) != t.ResponseSHA256 {
				return fmt.Errorf("%s: resposta divergente", t.Correlation)
			}
			count++
		}
		if err := scanner.Err(); err != nil {
			return err
		}
		if cmd == "replay" {
			fmt.Printf("%d respostas reproduzidas\n", count)
		}
		return nil
	default:
		return errors.New("comando desconhecido")
	}
}
func main() {
	if err := run(); err != nil {
		log.Fatal(err)
	}
}
