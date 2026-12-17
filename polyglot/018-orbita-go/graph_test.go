package main

import (
	"bytes"
	"strings"
	"testing"
)

func TestWaves(t *testing.T) {
	var output bytes.Buffer
	if err := run(strings.NewReader(`{"c":["a","b"],"b":[],"a":[],"d":["c"]}`), &output); err != nil {
		t.Fatal(err)
	}
	if output.String() != "[[\"a\",\"b\"],[\"c\"],[\"d\"]]\n" {
		t.Fatal(output.String())
	}
}

func TestInvalidGraph(t *testing.T) {
	for _, input := range []string{`{"a":["b"],"b":["a"]}`, `{"a":["missing"]}`, `{"a":[],"b":["a","a"]}`, `{"a":[],"a":[]}`, `{"a":null}`} {
		if err := run(strings.NewReader(input), &bytes.Buffer{}); err == nil {
			t.Fatal(input)
		}
	}
}

func TestCycleExcludesBlockedDependents(t *testing.T) {
	_, err := Plan(map[string][]string{"blocked": {"z"}, "z": {"a"}, "a": {"z"}})
	cycle, ok := err.(*CycleError)
	if !ok || strings.Join(cycle.Path, ",") != "a,z,a" {
		t.Fatalf("unexpected cycle: %v", err)
	}
}

func TestDependenciesAppearInEarlierWaves(t *testing.T) {
	graph := map[string][]string{
		"read": {}, "lint": {"read"}, "compile": {"read"},
		"bundle": {"compile", "lint"}, "publish": {"bundle"},
	}
	waves, err := Plan(graph)
	if err != nil {
		t.Fatal(err)
	}
	positions := map[string]int{}
	for index, wave := range waves {
		for _, task := range wave {
			if _, duplicate := positions[task]; duplicate {
				t.Fatalf("duplicate task: %s", task)
			}
			positions[task] = index
		}
	}
	if len(positions) != len(graph) {
		t.Fatal(waves)
	}
	for task, dependencies := range graph {
		for _, dependency := range dependencies {
			if positions[task] <= positions[dependency] {
				t.Fatalf("%s appears before or with %s", task, dependency)
			}
		}
	}
}
