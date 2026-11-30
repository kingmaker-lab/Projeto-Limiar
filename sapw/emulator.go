package main

import (
	"encoding/json"
	"errors"
	"fmt"
	"maps"
	"net/http"
	"net/url"
	"os"
	"path/filepath"
	"slices"
	"sort"
	"strconv"
	"strings"
	"sync"
)

type Contract struct {
	Collection  string
	Statuses    []string
	MaxQuantity int
}
type Order struct {
	ID       int
	Quantity int
	Status   string
	Version  int
}
type Event struct {
	ID      int
	OrderID int
	Type    string
}
type Receipt struct {
	Request string
	Status  int
	Order   Order
}
type State struct {
	Receipts map[string]Receipt `json:",omitempty"`
	Next     int
	Orders   map[int]Order
	Events   []Event
}
type Engine struct {
	mu       sync.Mutex
	contract Contract
	file     string
	state    State
}
type Reply struct {
	Status int
	Body   any
	Tag    string
}

func fail(status int, code string) Reply {
	return Reply{status, map[string]any{"error": map[string]string{"code": code, "message": strings.ReplaceAll(code, "_", " ")}}, ""}
}
func good(status int, o Order) Reply { return Reply{status, o, fmt.Sprintf("\"%d\"", o.Version)} }

func openEngine(c Contract, file string, seed int) (*Engine, error) {
	e := &Engine{contract: c, file: file, state: State{Next: 1, Orders: map[int]Order{}, Events: []Event{}}}
	data, err := os.ReadFile(file)
	if err == nil {
		err = json.Unmarshal(data, &e.state)
		if err == nil && (e.state.Next < 1 || e.state.Orders == nil) {
			err = errors.New("snapshot inválido")
		}
		return e, err
	}
	if !os.IsNotExist(err) {
		return nil, err
	}
	for i := 1; i <= seed; i++ {
		e.state.Orders[i] = Order{i, 1 + (i-1)%c.MaxQuantity, c.Statuses[0], 1}
		e.state.Next++
	}
	return e, nil
}
func (e *Engine) save(s State) error {
	f, err := os.CreateTemp(filepath.Dir(e.file), ".state-*")
	if err != nil {
		return err
	}
	defer os.Remove(f.Name())
	err = json.NewEncoder(f).Encode(s)
	if err == nil {
		err = f.Sync()
	}
	closeErr := f.Close()
	if err != nil {
		return err
	}
	if closeErr != nil {
		return closeErr
	}
	return os.Rename(f.Name(), e.file)
}
func listOrders(s State, c Contract, q url.Values) Reply {
	for k, v := range q {
		if len(v) != 1 || !slices.Contains([]string{"$top", "$skip", "$orderby", "$filter"}, k) {
			return fail(400, "unsupported_query")
		}
	}
	limit, skip := 100, 0
	for key, dst := range map[string]*int{"$top": &limit, "$skip": &skip} {
		if q.Has(key) {
			n, err := strconv.Atoi(q.Get(key))
			if err != nil || n < 0 || (key == "$top" && n > 100) {
				return fail(400, "invalid_page")
			}
			*dst = n
		}
	}
	filter := q.Get("$filter")
	status := ""
	if q.Has("$filter") {
		for _, v := range c.Statuses {
			if filter == "Status eq '"+v+"'" {
				status = v
			}
		}
		if status == "" {
			return fail(400, "invalid_filter")
		}
	}
	order := q.Get("$orderby")
	if order != "" && order != "ID asc" && order != "ID desc" {
		return fail(400, "invalid_order")
	}
	rows := []Order{}
	for _, v := range s.Orders {
		if status == "" || v.Status == status {
			rows = append(rows, v)
		}
	}
	sort.Slice(rows, func(i, j int) bool {
		if order == "ID desc" {
			return rows[i].ID > rows[j].ID
		}
		return rows[i].ID < rows[j].ID
	})
	skip = min(skip, len(rows))
	return Reply{200, map[string]any{"value": rows[skip : skip+min(limit, len(rows)-skip)]}, ""}
}
func (e *Engine) dispatch(method, path string, q url.Values, fields map[string]json.RawMessage, tag, keyDigest string) Reply {
	e.mu.Lock()
	defer e.mu.Unlock()
	if path == "/events" && method == "GET" {
		return Reply{200, map[string]any{"value": e.state.Events}, ""}
	}
	base := e.contract.Collection
	if path == base && method == "GET" {
		return listOrders(e.state, e.contract, q)
	}
	if len(q) > 0 {
		return fail(400, "unsupported_query")
	}
	var signature string
	if keyDigest != "" {
		encoded, err := json.Marshal([]any{method, path, tag, fields})
		if err != nil {
			return fail(400, "invalid_request")
		}
		signature = digest(encoded)
		if prior, ok := e.state.Receipts[keyDigest]; ok {
			if prior.Request != signature {
				return fail(409, "idempotency_conflict")
			}
			return good(prior.Status, prior.Order)
		}
	}
	id := e.state.Next
	var o Order
	if path != base {
		if !strings.HasPrefix(path, base+"(") || !strings.HasSuffix(path, ")") {
			return fail(404, "unknown_route")
		}
		var err error
		id, err = strconv.Atoi(path[len(base)+1 : len(path)-1])
		if err != nil {
			return fail(404, "unknown_order")
		}
		var ok bool
		o, ok = e.state.Orders[id]
		if !ok {
			return fail(404, "unknown_order")
		}
		if method == "GET" {
			return good(200, o)
		}
	}
	status := 200
	event := "OrderUpdated"
	switch {
	case path == base && method == "POST":
		var qty int
		if len(fields) != 1 || json.Unmarshal(fields["Quantity"], &qty) != nil || qty < 1 || qty > e.contract.MaxQuantity {
			return fail(400, "invalid_quantity")
		}
		o = Order{id, qty, e.contract.Statuses[0], 1}
		status = http.StatusCreated
		event = "OrderCreated"
	case path != base && (method == "PATCH" || method == "DELETE"):
		if tag == "" {
			return fail(428, "missing_precondition")
		}
		if tag != good(200, o).Tag {
			return fail(412, "version_conflict")
		}
		if method == "PATCH" {
			var next string
			i := slices.Index(e.contract.Statuses, o.Status)
			if len(fields) != 1 || json.Unmarshal(fields["Status"], &next) != nil {
				return fail(400, "invalid_status")
			}
			if i < 0 || i+1 >= len(e.contract.Statuses) || next != e.contract.Statuses[i+1] {
				return fail(409, "invalid_transition")
			}
			o.Status = next
			o.Version++
		} else {
			event = "OrderDeleted"
			status = 204
		}
	default:
		return fail(405, "unsupported_method")
	}
	s := e.state
	s.Orders = make(map[int]Order, len(e.state.Orders)+1)
	for k, v := range e.state.Orders {
		s.Orders[k] = v
	}
	if status == 204 {
		delete(s.Orders, id)
	} else {
		s.Orders[id] = o
	}
	if status == 201 {
		s.Next++
	}
	s.Events = append(s.Events, Event{len(s.Events) + 1, id, event})
	if keyDigest != "" {
		s.Receipts = maps.Clone(s.Receipts)
		if s.Receipts == nil {
			s.Receipts = make(map[string]Receipt)
		}
		s.Receipts[keyDigest] = Receipt{signature, status, o}
	}
	if err := e.save(s); err != nil {
		return fail(500, "snapshot_failure")
	}
	e.state = s
	return good(status, o)
}
