package main

import (
	"bytes"
	"embed"
	"encoding/json"
	"errors"
	"fmt"
	"io/fs"
	"path"
	"regexp"
	"slices"
	"sort"
	"strings"
	"time"
)

// The seed data is part of the program that is built (Spec C2, decision 4):
// one folder per company, readable JSON files inside.
//
//go:embed seed
var seedFiles embed.FS

// MVP 1 has one company, and the server serves it without a company argument.
const company = "kiezstrom"

// One company's folder holds these three files.
const (
	customersFile = "customers.json"
	contractsFile = "contracts.json"
	invoicesFile  = "invoices.json"
)

// euros is an amount of money in euros, kept as the seed file writes it, with
// exactly two decimals. It never becomes a floating-point number, so 0.00 is
// returned as 0.00 and no amount is rounded on its way through the server.
type euros string

var twoDecimals = regexp.MustCompile(`^(0|[1-9][0-9]*)\.[0-9]{2}$`)

// asWrittenWithTwoDecimals returns a number of a seed file as it is written,
// and refuses one that is not written with exactly two decimals.
func asWrittenWithTwoDecimals(data []byte, what, example string) (string, error) {
	if !twoDecimals.Match(data) {
		return "", fmt.Errorf("%s must be a number with two decimals, such as %s, not %s", what, example, data)
	}
	return string(data), nil
}

func (e *euros) UnmarshalJSON(data []byte) error {
	written, err := asWrittenWithTwoDecimals(data, "an amount in euros", "87.43")
	*e = euros(written)
	return err
}

func (e euros) MarshalJSON() ([]byte, error) {
	return []byte(e), nil
}

// centsPerKWh is a price per kWh in cents, kept as the seed file writes it,
// with two decimals as on a tariff sheet (32.00). Like euros, it never becomes
// a floating-point number.
type centsPerKWh string

func (c *centsPerKWh) UnmarshalJSON(data []byte) error {
	written, err := asWrittenWithTwoDecimals(data, "a price per kWh in cents", "32.00")
	*c = centsPerKWh(written)
	return err
}

func (c centsPerKWh) MarshalJSON() ([]byte, error) {
	return []byte(c), nil
}

// isoDate is a date as Spec C2, decision 2 fixes it: an ISO date such as
// 2026-03-01. When a seed file is read, it refuses anything else, and a day
// that does not exist.
type isoDate string

func (d *isoDate) UnmarshalJSON(data []byte) error {
	var written string
	if err := json.Unmarshal(data, &written); err == nil {
		if _, err := time.Parse(time.DateOnly, written); err == nil {
			*d = isoDate(written)
			return nil
		}
	}
	return fmt.Errorf(`a date must be an ISO date that exists, such as "2026-03-01", not %s`, data)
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

// The field names of a contract and of an invoice are fixed here and in the
// result schemas of get_contract and get_invoices (Spec C2, decision 2).
type contract struct {
	TariffName         string  `json:"tariff_name"`
	EnergyType         string  `json:"energy_type"`
	StartDate          isoDate `json:"start_date"`
	MinimumTermMonths  int     `json:"minimum_term_months"`
	MinimumTermEndDate isoDate `json:"minimum_term_end_date"`
	NoticePeriodWeeks  int     `json:"notice_period_weeks"`
	// Set only when the contract has already been cancelled; null otherwise.
	EndDate               *isoDate `json:"end_date"`
	MeterNumber           string   `json:"meter_number"`
	MonthlyAdvancePayment euros    `json:"monthly_advance_payment"`
}

type billingPeriod struct {
	From isoDate `json:"from"`
	To   isoDate `json:"to"`
}

type invoice struct {
	InvoiceNumber string        `json:"invoice_number"`
	BillingPeriod billingPeriod `json:"billing_period"`
	MeterNumber   string        `json:"meter_number"`
	// Pointers, so that a seed invoice that leaves a reading or the
	// consumption out is refused and not taken as 0 kWh.
	MeterReadingStart *int        `json:"meter_reading_start"`
	MeterReadingEnd   *int        `json:"meter_reading_end"`
	ConsumptionKWh    *int        `json:"consumption_kwh"`
	TariffName        string      `json:"tariff_name"`
	PricePerKWhCents  centsPerKWh `json:"price_per_kwh_cents"`
	BaseFee           euros       `json:"base_fee"`
	TotalAmount       euros       `json:"total_amount"`
	DueDate           isoDate     `json:"due_date"`
	// A pointer, so that a seed invoice that leaves the field out is refused
	// and not taken as unpaid.
	Paid *bool `json:"paid"`
}

// In the seed files a contract and an invoice name their customer. The Tools'
// answers do not repeat the number.
type seedContract struct {
	CustomerNumber string `json:"customer_number"`
	contract
}

type seedInvoice struct {
	CustomerNumber string `json:"customer_number"`
	invoice
}

// seedData is one company's data, read once and never changed afterwards.
// Every map is keyed by customerKey. Each customer has exactly one contract,
// and a customer's invoices are kept newest first.
type seedData struct {
	customers map[string]customer
	contracts map[string]contract
	invoices  map[string][]invoice
}

// readSeedData reads one company's folder into memory. A seed file that breaks
// a rule of the Spec stops the start, so a mistake in the data cannot become a
// wrong answer to an agent.
func readSeedData(files fs.FS, company string) (*seedData, error) {
	customersJSON, err := readSeedFile(files, company, customersFile)
	if err != nil {
		return nil, err
	}
	customers, err := customersByKey(customersJSON)
	if err != nil {
		return nil, wrongSeedFile(company, customersFile, err)
	}

	contractsJSON, err := readSeedFile(files, company, contractsFile)
	if err != nil {
		return nil, err
	}
	contracts, err := contractsByKey(contractsJSON, customers)
	if err != nil {
		return nil, wrongSeedFile(company, contractsFile, err)
	}

	invoicesJSON, err := readSeedFile(files, company, invoicesFile)
	if err != nil {
		return nil, err
	}
	invoices, err := invoicesByKey(invoicesJSON, customers)
	if err != nil {
		return nil, wrongSeedFile(company, invoicesFile, err)
	}

	return &seedData{customers: customers, contracts: contracts, invoices: invoices}, nil
}

func seedFilePath(company, name string) string {
	return path.Join("seed", company, name)
}

func readSeedFile(files fs.FS, company, name string) ([]byte, error) {
	file := seedFilePath(company, name)
	content, err := fs.ReadFile(files, file)
	if err != nil {
		return nil, fmt.Errorf("the seed file %s cannot be read: %w. Put the file back in the folder kiezstrom/crm/ and %s", file, err, buildAgain)
	}
	return content, nil
}

// wrongSeedFile says which seed file breaks a rule, and what to do next.
func wrongSeedFile(company, name string, broken error) error {
	return fmt.Errorf("the seed file %s is wrong: %w. Correct the file in the folder kiezstrom/crm/ and %s", seedFilePath(company, name), broken, buildAgain)
}

// The seed files are built into the program, so a corrected file changes
// nothing until the program is built again.
const buildAgain = "build the mock CRM again, or start it again with go run, which builds it"

// decodeSeedList reads a seed file's JSON list. A field that the Tool's result
// does not have is refused, so a mistyped field name is found.
func decodeSeedList[entry any](listJSON []byte, mustBe string) ([]entry, error) {
	var list []entry
	decoder := json.NewDecoder(bytes.NewReader(listJSON))
	decoder.DisallowUnknownFields()
	if err := decoder.Decode(&list); err != nil {
		return nil, fmt.Errorf("it must be %s: %w", mustBe, err)
	}
	return list, nil
}

func customersByKey(customersJSON []byte) (map[string]customer, error) {
	customers, err := decodeSeedList[customer](customersJSON,
		"a JSON list of customers with the fields of get_customer and no others")
	if err != nil {
		return nil, err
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

func contractsByKey(contractsJSON []byte, customers map[string]customer) (map[string]contract, error) {
	contracts, err := decodeSeedList[seedContract](contractsJSON,
		"a JSON list of contracts, each with customer_number and the fields of get_contract and no others")
	if err != nil {
		return nil, err
	}

	byKey := map[string]contract{}
	for _, c := range contracts {
		key := customerKey(c.CustomerNumber)
		if _, known := customers[key]; !known {
			return nil, fmt.Errorf("a contract names the customer number %q, and %s holds no such customer", c.CustomerNumber, customersFile)
		}
		if err := checkContract(c.contract); err != nil {
			return nil, fmt.Errorf("the contract of customer %s: %w", c.CustomerNumber, err)
		}
		if _, twice := byKey[key]; twice {
			return nil, fmt.Errorf("the customer %s has two contracts, and each customer has exactly one", c.CustomerNumber)
		}
		byKey[key] = c.contract
	}
	for key, c := range customers {
		if _, has := byKey[key]; !has {
			return nil, fmt.Errorf("the customer %s has no contract, and each customer has exactly one", c.CustomerNumber)
		}
	}
	return byKey, nil
}

func invoicesByKey(invoicesJSON []byte, customers map[string]customer) (map[string][]invoice, error) {
	invoices, err := decodeSeedList[seedInvoice](invoicesJSON,
		"a JSON list of invoices, each with customer_number and the fields of get_invoices and no others")
	if err != nil {
		return nil, err
	}

	byKey := map[string][]invoice{}
	numbers := map[string]bool{}
	for _, inv := range invoices {
		key := customerKey(inv.CustomerNumber)
		if _, known := customers[key]; !known {
			return nil, fmt.Errorf("the invoice %q names the customer number %q, and %s holds no such customer", inv.InvoiceNumber, inv.CustomerNumber, customersFile)
		}
		if err := checkInvoice(inv.invoice); err != nil {
			return nil, fmt.Errorf("the invoice %q of customer %s: %w", inv.InvoiceNumber, inv.CustomerNumber, err)
		}
		if numbers[inv.InvoiceNumber] {
			return nil, fmt.Errorf("the invoice number %s appears twice, and each invoice needs a number of its own", inv.InvoiceNumber)
		}
		numbers[inv.InvoiceNumber] = true
		byKey[key] = append(byKey[key], inv.invoice)
	}
	for _, ofCustomer := range byKey {
		// Newest first, by the end of the billing period. ISO dates sort as text.
		sort.SliceStable(ofCustomer, func(a, b int) bool {
			return ofCustomer[a].BillingPeriod.To > ofCustomer[b].BillingPeriod.To
		})
	}
	return byKey, nil
}

type namedText struct{ field, text string }

// missingText names the first field that is missing or empty. seedEntry says
// what the fields belong to: a customer, a contract or an invoice.
func missingText(texts []namedText, seedEntry string) error {
	for _, t := range texts {
		if t.text == "" {
			return fmt.Errorf("the field %s is missing or empty, and every %s needs it", t.field, seedEntry)
		}
	}
	return nil
}

func checkCustomer(c customer) error {
	return missingText([]namedText{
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
	}, "customer")
}

func checkContract(c contract) error {
	if err := missingText([]namedText{
		{"tariff_name", c.TariffName},
		{"energy_type", c.EnergyType},
		{"start_date", string(c.StartDate)},
		{"minimum_term_end_date", string(c.MinimumTermEndDate)},
		{"meter_number", c.MeterNumber},
		{"monthly_advance_payment", string(c.MonthlyAdvancePayment)},
	}, "contract"); err != nil {
		return err
	}
	if c.MinimumTermMonths < 1 {
		return errors.New("the field minimum_term_months is missing or below 1, and every contract needs a minimum term in whole months")
	}
	if c.NoticePeriodWeeks < 1 {
		return errors.New("the field notice_period_weeks is missing or below 1, and every contract needs a notice period in whole weeks")
	}
	return nil
}

func checkInvoice(inv invoice) error {
	if err := missingText([]namedText{
		{"invoice_number", inv.InvoiceNumber},
		{"billing_period.from", string(inv.BillingPeriod.From)},
		{"billing_period.to", string(inv.BillingPeriod.To)},
		{"meter_number", inv.MeterNumber},
		{"tariff_name", inv.TariffName},
		{"price_per_kwh_cents", string(inv.PricePerKWhCents)},
		{"base_fee", string(inv.BaseFee)},
		{"total_amount", string(inv.TotalAmount)},
		{"due_date", string(inv.DueDate)},
	}, "invoice"); err != nil {
		return err
	}
	if inv.Paid == nil {
		return errors.New("the field paid is missing, and every invoice needs it as true or false")
	}
	if inv.BillingPeriod.From > inv.BillingPeriod.To {
		return fmt.Errorf("the billing period ends (%s) before it starts (%s)", inv.BillingPeriod.To, inv.BillingPeriod.From)
	}
	for _, kWh := range []struct {
		field string
		value *int
	}{
		{"meter_reading_start", inv.MeterReadingStart},
		{"meter_reading_end", inv.MeterReadingEnd},
		{"consumption_kwh", inv.ConsumptionKWh},
	} {
		if kWh.value == nil {
			return fmt.Errorf("the field %s is missing, and every invoice needs it as a whole number of kWh", kWh.field)
		}
	}
	start, end, consumption := *inv.MeterReadingStart, *inv.MeterReadingEnd, *inv.ConsumptionKWh
	if start < 0 {
		return fmt.Errorf("meter_reading_start (%d) is below 0, and a meter reading is 0 kWh or more", start)
	}
	if end < 0 {
		return fmt.Errorf("meter_reading_end (%d) is below 0, and a meter reading is 0 kWh or more", end)
	}
	if end-start != consumption {
		return fmt.Errorf("consumption_kwh (%d) is not meter_reading_end (%d) minus meter_reading_start (%d)", consumption, end, start)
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

// contract returns the contract of the customer with exactly this number, or
// false when there is no such customer.
func (s *seedData) contract(customerNumber string) (contract, bool) {
	c, found := s.contracts[customerKey(customerNumber)]
	return c, found
}

// invoicesNewestFirst returns the invoices of the customer with exactly this
// number, newest first, or false when there is no such customer. A customer
// without invoices gets an empty list.
func (s *seedData) invoicesNewestFirst(customerNumber string) ([]invoice, bool) {
	key := customerKey(customerNumber)
	if _, found := s.customers[key]; !found {
		return nil, false
	}
	return append([]invoice{}, s.invoices[key]...), true
}
