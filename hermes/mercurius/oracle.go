package main

import (
	"encoding/json"
	"log"
	"os"
)

type document struct {
	Kind                         string
	Gross, Discount, DeclaredNet int32
}

func expected(d document) string {
	switch {
	case d.Kind != "NFE" && d.Kind != "CTE":
		return "UNKNOWN_KIND"
	case d.Gross <= 0 || d.Discount < 0 || d.Discount > d.Gross:
		return "INVALID_AMOUNTS"
	case d.Gross-d.Discount != d.DeclaredNet:
		return "NET_MISMATCH"
	default:
		return "OK"
	}
}

func main() {
	var documents []document
	if err := json.NewDecoder(os.Stdin).Decode(&documents); err != nil {
		log.Fatal(err)
	}
	codes := make([]string, len(documents))
	for i, d := range documents {
		codes[i] = expected(d)
	}
	if err := json.NewEncoder(os.Stdout).Encode(codes); err != nil {
		log.Fatal(err)
	}
}
