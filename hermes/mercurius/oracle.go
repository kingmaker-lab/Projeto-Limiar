package main

import (
	"encoding/json"
	"log"
	"math/big"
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
	if len(os.Args) == 2 && os.Args[1] == "decimal" {
		decimalOracle()
		return
	}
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

func decimalOracle() {
	var cases []struct{ Gross, Discount string }
	if err := json.NewDecoder(os.Stdin).Decode(&cases); err != nil {
		log.Fatal(err)
	}
	values := make([]string, len(cases))
	for i, c := range cases {
		gross, grossOK := new(big.Rat).SetString(c.Gross)
		discount, discountOK := new(big.Rat).SetString(c.Discount)
		if !grossOK || !discountOK {
			log.Fatalf("invalid decimal at index %d", i)
		}
		rounded := gross.Sub(gross, discount).FloatString(2)
		if rounded == "-0.00" {
			rounded = "0.00"
		}
		values[i] = rounded
	}
	if err := json.NewEncoder(os.Stdout).Encode(values); err != nil {
		log.Fatal(err)
	}
}
