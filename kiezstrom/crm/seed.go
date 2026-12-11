package main

import (
	"bytes"
	"embed"
	"encoding/json"
	"fmt"
	"io/fs"
	"path"
	"regexp"
	"slices"
	"strings"
)

// The seed data is part of the program that is built (Spec C2, decision 4):
// one folder per company, readable JSON files inside.
//
//go:embed seed
var seedFiles embed.FS

// MVP 1 has one company, and the server serves it without a company argument.
const company = "kiezstrom"

const customersFile = "customers.json"

// euros is an amount of money in euros, kept as the seed file writes it, with
// exactly two decimals. It never becomes a floating-point number, so 0.00 is
// returned as 0.00 and no amount is rounded on its way through the server.
type euros string

var twoDecimals = regexp.MustCompile(`^(0|[1-9][0-9]*)\.[0-9]{2}$`)

func (e *euros) UnmarshalJSON(data []byte) error {
	if !twoDecimals.Match(data) {
		return fmt.Errorf("an amount in euros must be a number with two decimals, such as 87.43, not %s", data)
	}
	*e = euros(data)
	return nil
}

func (e euros) MarshalJSON() ([]byte, error) {
	return []byte(e), nil
}

// paymentStatus is one of the three values of Spec C2, decision 2. Like euros,
// it refuses any other value when a seed file is read.
type paymentStatus string

var paymentStatuses = []string{"up to date", "overdue", "payment plan"}

func (p *paymentStatus) UnmarshalJSON(data []byte) error {
	var written string
	if err := json.Unmarshal(data, &written); err == nil && slices.Contains(paymentStatuses, written) {
		*p = paymentStatus(written)
		return nil
	}
	return fmt.Errorf("payment_status must be one of: %s, not %s", quotedList(paymentStatuses), data)
}

func quotedList(values []string) string {
	return `"` + strings.Join(values, `", "`) + `"`
}

// The field names are fixed by Spec C2, decision 2: an agent's Caller
// verification matches the fields of get_customer by name.
type address struct {
	Street      string `json:"street"`
	HouseNumber string `json:"house_number"`
	Postcode    string `json:"postcode"`
	City        string `json:"city"`
}

type customer struct {
	CustomerNumber string        `json:"customer_number"`
	Name           string        `json:"name"`
	Address        address       `json:"address"`
	Email          string        `json:"email"`
	PaymentMethod  string        `json:"payment_method"`
	PaymentStatus  paymentStatus `json:"payment_status"`
	AmountOverdue  euros         `json:"amount_overdue"`
}

// seedData is one company's data, read once and never changed afterwards.
type seedData struct {
	customers map[string]customer
}

// readSeedData reads one company's folder into memory. A seed file that breaks
// a rule of the Spec stops the start, so a mistake in the data cannot become a
// wrong answer to an agent.
func readSeedData(files fs.FS, company string) (*seedData, error) {
	file := path.Join("seed", company, customersFile)
	content, err := fs.ReadFile(files, file)
	if err != nil {
		return nil, fmt.Errorf("the seed file %s cannot be read: %w. Put the file back in the folder kiezstrom/crm/ and %s", file, err, buildAgain)
	}
	customers, err := customersByKey(content)
	if err != nil {
		return nil, fmt.Errorf("the seed file %s is wrong: %w. Correct the file in the folder kiezstrom/crm/ and %s", file, err, buildAgain)
	}
	return &seedData{customers: customers}, nil
}

// The seed files are built into the program, so a corrected file changes
// nothing until the program is built again.
const buildAgain = "build the mock CRM again, or start it again with go run, which builds it"

func customersByKey(customersJSON []byte) (map[string]customer, error) {
	var customers []customer
	decoder := json.NewDecoder(bytes.NewReader(customersJSON))
	decoder.DisallowUnknownFields()
	if err := decoder.Decode(&customers); err != nil {
		return nil, fmt.Errorf("it must be a JSON list of customers with the fields of get_customer and no others: %w", err)
	}

	byKey := map[string]customer{}
	for _, c := range customers {
		if err := checkCustomer(c); err != nil {
			return nil, fmt.Errorf("customer %q: %w", c.CustomerNumber, err)
		}
		key := customerKey(c.CustomerNumber)
		if _, twice := byKey[key]; twice {
			return nil, fmt.Errorf("the customer number %s appears twice, and each customer needs a number of their own", c.CustomerNumber)
		}
		byKey[key] = c
	}
	return byKey, nil
}

func checkCustomer(c customer) error {
	texts := []struct{ field, text string }{
		{"customer_number", c.CustomerNumber},
		{"name", c.Name},
		{"address.street", c.Address.Street},
		{"address.house_number", c.Address.HouseNumber},
		{"address.postcode", c.Address.Postcode},
		{"address.city", c.Address.City},
		{"email", c.Email},
		{"payment_method", c.PaymentMethod},
		{"payment_status", string(c.PaymentStatus)},
		{"amount_overdue", string(c.AmountOverdue)},
	}
	for _, t := range texts {
		if t.text == "" {
			return fmt.Errorf("the field %s is missing or empty, and every customer needs it", t.field)
		}
	}
	return nil
}

// customerKey applies the one tolerance of Spec C2, decision 2: upper and lower
// case and the spaces around a customer number do not matter. Nothing else is
// tolerated, so K1001 is not K-1001.
func customerKey(customerNumber string) string {
	return strings.ToUpper(strings.TrimSpace(customerNumber))
}

// customer returns the customer with exactly this number, or false. It never
// returns a near match.
func (s *seedData) customer(customerNumber string) (customer, bool) {
	c, found := s.customers[customerKey(customerNumber)]
	return c, found
}
