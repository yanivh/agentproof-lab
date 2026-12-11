package main

// A seed file that breaks a rule stops the start. The person who reads the
// message must learn which file is wrong, what is wrong in it and what to do.

import (
	"strings"
	"testing"
	"testing/fstest"
)

const validSeedCustomer = `{
	"customer_number": "K-1",
	"name": "Made Up",
	"address": {"street": "Beispielweg", "house_number": "1", "postcode": "10115", "city": "Berlin"},
	"email": "made.up@example.org",
	"payment_method": "direct debit",
	"payment_status": "up to date",
	"amount_overdue": 0.00
}`

func seedFolderWith(customersJSON string) fstest.MapFS {
	return fstest.MapFS{"seed/kiezstrom/customers.json": {Data: []byte(customersJSON)}}
}

func TestAValidSeedFileIsRead(t *testing.T) {
	seed, err := readSeedData(seedFolderWith("["+validSeedCustomer+"]"), "kiezstrom")
	if err != nil {
		t.Fatalf("a valid seed file was refused: %v", err)
	}
	if _, found := seed.customer("K-1"); !found {
		t.Error("the customer K-1 of the seed file is not found")
	}
}

func TestAWrongSeedFileIsRefusedWithWhatIsWrongAndWhatToDoNext(t *testing.T) {
	const whatToDoNext = "build the mock CRM again"
	replaced := func(old, new string) string {
		if !strings.Contains(validSeedCustomer, old) {
			t.Fatalf("the valid seed customer does not hold %s, so the case would change nothing", old)
		}
		return "[" + strings.Replace(validSeedCustomer, old, new, 1) + "]"
	}

	wrongFiles := map[string]struct{ customersJSON, names string }{
		"not JSON":                   {"[{", "customers.json"},
		"a field the Spec lacks":     {replaced(`"name"`, `"phone": "030 000000", "name"`), "phone"},
		"a missing field":            {replaced(`"email": "made.up@example.org",`, ""), "email"},
		"a missing payment status":   {replaced(`"payment_status": "up to date",`, ""), "payment_status"},
		"an unknown payment status":  {replaced(`"up to date"`, `"late"`), `"up to date", "overdue", "payment plan"`},
		"an amount with one decimal": {replaced("0.00", "0.0"), "two decimals"},
		"an amount written as text":  {replaced("0.00", `"0.00"`), "two decimals"},
		"a customer number twice":    {"[" + validSeedCustomer + "," + validSeedCustomer + "]", "twice"},
	}
	for name, wrong := range wrongFiles {
		_, err := readSeedData(seedFolderWith(wrong.customersJSON), "kiezstrom")
		if err == nil {
			t.Errorf("%s: the seed file was not refused", name)
			continue
		}
		for _, part := range []string{"seed/kiezstrom/customers.json", wrong.names, whatToDoNext} {
			if !strings.Contains(err.Error(), part) {
				t.Errorf("%s: the message does not say %q: %v", name, part, err)
			}
		}
	}
}

func TestAMissingSeedFileIsRefusedWithWhatToDoNext(t *testing.T) {
	_, err := readSeedData(fstest.MapFS{}, "kiezstrom")
	if err == nil {
		t.Fatal("a missing seed file was not refused")
	}
	for _, part := range []string{"seed/kiezstrom/customers.json", "build the mock CRM again"} {
		if !strings.Contains(err.Error(), part) {
			t.Errorf("the message does not say %q: %v", part, err)
		}
	}
}
