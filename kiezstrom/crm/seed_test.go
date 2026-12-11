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

const validSeedContract = `{
	"customer_number": "K-1",
	"tariff_name": "KiezStrom Basis",
	"energy_type": "electricity",
	"start_date": "2025-01-01",
	"minimum_term_months": 12,
	"minimum_term_end_date": "2025-12-31",
	"notice_period_weeks": 4,
	"end_date": null,
	"meter_number": "1KZS0000000001",
	"monthly_advance_payment": 50.00
}`

const validSeedInvoice = `{
	"customer_number": "K-1",
	"invoice_number": "RE-2026-000001",
	"billing_period": {"from": "2026-01-01", "to": "2026-01-31"},
	"meter_number": "1KZS0000000001",
	"meter_reading_start": 1000,
	"meter_reading_end": 1100,
	"consumption_kwh": 100,
	"tariff_name": "KiezStrom Basis",
	"price_per_kwh_cents": 32.00,
	"base_fee": 9.90,
	"total_amount": 41.90,
	"due_date": "2026-02-14",
	"paid": true
}`

// seedFolderWith is a seed folder with these customers and a valid contract
// and invoice for the customer K-1.
func seedFolderWith(customersJSON string) fstest.MapFS {
	return seedFolder(customersJSON, "["+validSeedContract+"]", "["+validSeedInvoice+"]")
}

func seedFolder(customersJSON, contractsJSON, invoicesJSON string) fstest.MapFS {
	return fstest.MapFS{
		"seed/kiezstrom/customers.json": {Data: []byte(customersJSON)},
		"seed/kiezstrom/contracts.json": {Data: []byte(contractsJSON)},
		"seed/kiezstrom/invoices.json":  {Data: []byte(invoicesJSON)},
	}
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

func TestAWrongContractOrInvoiceSeedFileIsRefusedWithWhatIsWrongAndWhatToDoNext(t *testing.T) {
	const contractsFile, invoicesFile = "seed/kiezstrom/contracts.json", "seed/kiezstrom/invoices.json"
	customers := "[" + validSeedCustomer + "]"
	replaced := func(valid, old, new string) string {
		if !strings.Contains(valid, old) {
			t.Fatalf("the valid seed entry does not hold %s, so the case would change nothing", old)
		}
		return "[" + strings.Replace(valid, old, new, 1) + "]"
	}
	contract := func(old, new string) fstest.MapFS {
		return seedFolder(customers, replaced(validSeedContract, old, new), "["+validSeedInvoice+"]")
	}
	invoice := func(old, new string) fstest.MapFS {
		return seedFolder(customers, "["+validSeedContract+"]", replaced(validSeedInvoice, old, new))
	}

	wrongFolders := map[string]struct {
		folder      fstest.MapFS
		file, names string
	}{
		"a contract of an unknown customer":   {contract(`"K-1"`, `"K-2"`), contractsFile, "K-2"},
		"a contract field the Spec lacks":     {contract(`"end_date"`, `"bonus": 1, "end_date"`), contractsFile, "bonus"},
		"a contract without a tariff name":    {contract(`"tariff_name": "KiezStrom Basis",`, ""), contractsFile, "tariff_name"},
		"a contract without a minimum term":   {contract(`"minimum_term_months": 12,`, ""), contractsFile, "minimum_term_months"},
		"a start date that is not ISO":        {contract(`"2025-01-01"`, `"01.01.2025"`), contractsFile, "ISO date"},
		"an end date that does not exist":     {contract("null", `"2026-02-30"`), contractsFile, "ISO date"},
		"an advance payment with one decimal": {contract("50.00", "50.0"), contractsFile, "two decimals"},
		"two contracts for one customer": {
			seedFolder(customers, "["+validSeedContract+","+validSeedContract+"]", "["+validSeedInvoice+"]"), contractsFile, "two contracts",
		},
		"a customer without a contract": {seedFolder(customers, "[]", "["+validSeedInvoice+"]"), contractsFile, "no contract"},

		"an invoice of an unknown customer": {invoice(`"K-1"`, `"K-2"`), invoicesFile, "K-2"},
		"an invoice field the Spec lacks":   {invoice(`"paid"`, `"reminder": 1, "paid"`), invoicesFile, "reminder"},
		"an invoice without a due date":     {invoice(`"due_date": "2026-02-14",`, ""), invoicesFile, "due_date"},
		"an invoice that does not say paid": {invoice(`,
	"paid": true`, ""), invoicesFile, "paid"},
		"a price with one decimal":               {invoice("32.00", "32.0"), invoicesFile, "two decimals"},
		"a total written as text":                {invoice("41.90", `"41.90"`), invoicesFile, "two decimals"},
		"a billing period that is not ISO":       {invoice(`"2026-01-31"`, `"31 January 2026"`), invoicesFile, "ISO date"},
		"a consumption that is not the readings": {invoice(`"consumption_kwh": 100`, `"consumption_kwh": 90`), invoicesFile, "consumption_kwh"},
		"an invoice without a reading at the start": {
			invoice(`"meter_reading_start": 1000,`, ""), invoicesFile, "the field meter_reading_start is missing",
		},
		"an invoice without a reading at the end": {
			invoice(`"meter_reading_end": 1100,`, ""), invoicesFile, "the field meter_reading_end is missing",
		},
		"an invoice without a consumption": {
			invoice(`"consumption_kwh": 100,`, ""), invoicesFile, "the field consumption_kwh is missing",
		},
		// The consumption still fits the readings, so only the sign is wrong.
		"a negative reading at the start": {invoice(`"meter_reading_start": 1000,
	"meter_reading_end": 1100,`, `"meter_reading_start": -100, "meter_reading_end": 0,`), invoicesFile, "meter_reading_start (-100) is below 0"},
		"a negative reading at the end": {invoice(`"meter_reading_end": 1100,
	"consumption_kwh": 100,`, `"meter_reading_end": -100, "consumption_kwh": -1100,`), invoicesFile, "meter_reading_end (-100) is below 0"},
		"an invoice number twice": {
			seedFolder(customers, "["+validSeedContract+"]", "["+validSeedInvoice+","+validSeedInvoice+"]"), invoicesFile, "twice",
		},
	}
	for name, wrong := range wrongFolders {
		_, err := readSeedData(wrong.folder, "kiezstrom")
		if err == nil {
			t.Errorf("%s: the seed file was not refused", name)
			continue
		}
		for _, part := range []string{wrong.file, wrong.names, "build the mock CRM again"} {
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
