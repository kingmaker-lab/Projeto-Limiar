package main

import (
	"fmt"
	"regexp"
	"slices"
)

var identifier = regexp.MustCompile(`^[A-Za-z0-9_-]{1,64}$`)

type CycleError struct {
	Path []string `json:"cycle"`
}

func (e *CycleError) Error() string {
	return fmt.Sprintf("cycle detected: %v", e.Path)
}

func findCycle(graph map[string][]string, blocked []string) *CycleError {
	visited := map[string]bool{}
	active := map[string]int{}
	var path []string
	var visit func(string) *CycleError
	visit = func(task string) *CycleError {
		if index, ok := active[task]; ok {
			cycle := append(slices.Clone(path[index:]), task)
			return &CycleError{Path: cycle}
		}
		if visited[task] {
			return nil
		}
		visited[task] = true
		active[task] = len(path)
		path = append(path, task)
		dependencies := slices.Clone(graph[task])
		slices.Sort(dependencies)
		for _, dependency := range dependencies {
			if cycle := visit(dependency); cycle != nil {
				return cycle
			}
		}
		path = path[:len(path)-1]
		delete(active, task)
		return nil
	}
	for _, task := range blocked {
		if cycle := visit(task); cycle != nil {
			return cycle
		}
	}
	return nil
}

func Plan(graph map[string][]string) ([][]string, error) {
	if len(graph) == 0 || len(graph) > 10000 {
		return nil, fmt.Errorf("expected 1 to 10000 tasks")
	}
	remaining := make(map[string]int, len(graph))
	dependents := make(map[string][]string, len(graph))
	ready := []string{}
	edges := 0
	for task, dependencies := range graph {
		if !identifier.MatchString(task) {
			return nil, fmt.Errorf("invalid task %q", task)
		}
		edges += len(dependencies)
		if edges > 100000 {
			return nil, fmt.Errorf("too many dependencies")
		}
		if len(dependencies) == 0 {
			ready = append(ready, task)
		}
		remaining[task] = len(dependencies)
		seen := map[string]bool{}
		for _, dependency := range dependencies {
			if _, exists := graph[dependency]; !exists || seen[dependency] {
				return nil, fmt.Errorf("%s: missing or repeated dependency %q", task, dependency)
			}
			seen[dependency] = true
			dependents[dependency] = append(dependents[dependency], task)
		}
	}
	var waves [][]string
	completed := 0
	for len(ready) > 0 {
		slices.Sort(ready)
		waves = append(waves, ready)
		completed += len(ready)
		next := []string{}
		for _, task := range ready {
			for _, dependent := range dependents[task] {
				remaining[dependent]--
				if remaining[dependent] == 0 {
					next = append(next, dependent)
				}
			}
		}
		ready = next
	}
	if completed != len(graph) {
		blocked := []string{}
		for task, dependencies := range remaining {
			if dependencies > 0 {
				blocked = append(blocked, task)
			}
		}
		slices.Sort(blocked)
		return nil, findCycle(graph, blocked)
	}
	return waves, nil
}
