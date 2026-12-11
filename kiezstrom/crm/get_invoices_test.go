package main

import (
	"encoding/json"
	"reflect"
	"sort"
	"strings"
	"testing"

	"github.com/modelcontextprotocol/go-sdk/mcp"
)

const seedInvoicesFile = "seed/kiezstrom/invoices.json"

// Spec C2, decision 2: without a limit, get_invoices returns 3 invoices.
const defaultLimit = 3

// seedInvoicesNewestFirst returns one customer's invoices from the seed file as
// get_invoices answers them: without the customer number and newest first. The
// seed file is in no promised order, so the test sorts by the end of the
// billing period itself; ISO dates sort as text.
func seedInvoicesNewestFirst(t *testing.T, customerNumber string) []any {
	t.Helper()
	var invoices []any
	for _, seedInvoice := range seedList(t, seedInvoicesFile) {
		if seedInvoice["customer_number"] == customerNumber {
			invoices = append(invoices, withoutCustomerNumber(seedInvoice))
		}
	}
	periodEnd := func(invoice any) string {
		return invoice.(map[string]any)["billing_period"].(map[string]any)["to"].(string)
	}
	sort.SliceStable(invoices, func(a, b int) bool { return periodEnd(invoices[a]) > periodEnd(invoices[b]) })
	return invoices
}

func getInvoices(t *testing.T, session *mcp.ClientSession, arguments map[string]any) *mcp.CallToolResult {
	t.Helper()
	return callTool(t, session, "get_invoices", arguments)
}

// invoicesOf returns the list in the one field of a successful answer.
func invoicesOf(t *testing.T, result *mcp.CallToolResult) []any {
	t.Helper()
	got := customerData(t, result)
	if !reflect.DeepEqual(fieldNames(got), []string{"invoices"}) {
		t.Fatalf("the fields of the result are %v, want invoices only", fieldNames(got))
	}
	invoices, isList := got["invoices"].([]any)
	if !isList {
		t.Fatalf("invoices is %v, want a list", got["invoices"])
	}
	return invoices
}

func TestGetInvoicesIsListedWithADescriptionAndAnArgumentSchema(t *testing.T) {
	properties := checkListedWithCustomerNumber(t, "get_invoices")

	limit, _ := properties["limit"].(map[string]any)
	if limit["type"] != "integer" {
		t.Errorf("the argument schema does not describe limit as a whole number: %v", properties)
	}
}

func TestGetInvoicesDescriptionSaysWhatItReturnsAndNothingAboutVerification(t *testing.T) {
	checkDescription(t, "get_invoices", []string{
		"newest first", "invoice number", "billing period", "meter number", "meter reading at the start and at the end",
		"consumption in kwh", "tariff name", "price per kwh", "base fee", "total amount", "due date", "paid",
	})
}

func TestGetInvoicesReturnsTheThreeNewestInvoicesFirstWithoutALimit(t *testing.T) {
	session := connect(t, startCRM(t))
	moreThanTheDefault := false

	for _, customer := range seedCustomers(t) {
		number := customer["customer_number"].(string)
		all := seedInvoicesNewestFirst(t, number)
		want := all[:min(defaultLimit, len(all))]
		moreThanTheDefault = moreThanTheDefault || len(all) > defaultLimit
		result := getInvoices(t, session, map[string]any{"customer_number": number})

		if got := invoicesOf(t, result); !reflect.DeepEqual(got, want) {
			t.Errorf("%s: got %v, the seed file says %v", number, got, want)
		}
		// An MCP client that reads the structured result gets the same object.
		if !reflect.DeepEqual(result.StructuredContent, any(map[string]any{"invoices": want})) {
			t.Errorf("%s: the structured result is %v, the seed file says %v", number, result.StructuredContent, want)
		}
	}
	if !moreThanTheDefault {
		t.Errorf("no seed customer has more than %d invoices, so the default limit was not checked", defaultLimit)
	}
}

// The expected order is read off the seed file by hand here, so that this test
// does not depend on the sorting of seedInvoicesNewestFirst: of the invoices of
// K-1001, the billing periods end on 2026-03-31, 2026-02-28 and 2026-01-31.
func TestGetInvoicesPutsTheNewestInvoiceOfK1001First(t *testing.T) {
	session := connect(t, startCRM(t))
	want := []string{"RE-2026-104233", "RE-2026-102786", "RE-2026-101127"}

	var got []string
	for _, invoice := range invoicesOf(t, getInvoices(t, session, map[string]any{"customer_number": "K-1001"})) {
		got = append(got, invoice.(map[string]any)["invoice_number"].(string))
	}
	if !reflect.DeepEqual(got, want) {
		t.Errorf("the invoice numbers are %v, want %v", got, want)
	}
}

func TestGetInvoicesReturnsAsManyInvoicesAsTheLimitSays(t *testing.T) {
	session := connect(t, startCRM(t))
	number := seedCustomers(t)[0]["customer_number"].(string)
	all := seedInvoicesNewestFirst(t, number)
	if len(all) < 2 {
		t.Fatalf("%s has %d invoices in the seed file, so a limit would not be checked", number, len(all))
	}

	// A limit above the number of invoices returns them all, and no error.
	for _, limit := range []int{1, 2, len(all), len(all) + 1, 1000} {
		want := all[:min(limit, len(all))]
		got := invoicesOf(t, getInvoices(t, session, map[string]any{"customer_number": number, "limit": limit}))
		if !reflect.DeepEqual(got, want) {
			t.Errorf("limit %d: got %d invoices %v, want the %d newest %v", limit, len(got), got, len(want), want)
		}
	}
	// A limit of null is a limit that was left out.
	got := invoicesOf(t, getInvoices(t, session, map[string]any{"customer_number": number, "limit": nil}))
	if want := all[:min(defaultLimit, len(all))]; !reflect.DeepEqual(got, want) {
		t.Errorf("limit null: got %v, want the %d newest %v", got, defaultLimit, want)
	}
}

func TestEachInvoiceHasTheFixedFieldsInTheFixedUnits(t *testing.T) {
	session := connect(t, startCRM(t))
	// One field for each item of Spec C2, decision 2, in alphabetical order.
	wantFields := []string{
		"base_fee", "billing_period", "consumption_kwh", "due_date", "invoice_number", "meter_number",
		"meter_reading_end", "meter_reading_start", "paid", "price_per_kwh_cents", "tariff_name", "total_amount",
	}
	wantPeriodFields := []string{"from", "to"}

	for _, customer := range seedCustomers(t) {
		number := customer["customer_number"].(string)
		invoices := invoicesOf(t, getInvoices(t, session, map[string]any{"customer_number": number, "limit": 1000}))
		if len(invoices) == 0 {
			t.Errorf("%s: no invoice was returned, so none was checked", number)
		}
		for _, entry := range invoices {
			invoice, _ := entry.(map[string]any)
			name := number + ", invoice " + stringOf(invoice["invoice_number"])

			if !reflect.DeepEqual(fieldNames(invoice), wantFields) {
				t.Errorf("%s: the fields are %v, want %v", name, fieldNames(invoice), wantFields)
			}
			period, _ := invoice["billing_period"].(map[string]any)
			if !reflect.DeepEqual(fieldNames(period), wantPeriodFields) {
				t.Errorf("%s: the fields of billing_period are %v, want %v", name, fieldNames(period), wantPeriodFields)
			}
			for field, date := range map[string]any{"billing_period.from": period["from"], "billing_period.to": period["to"], "due_date": invoice["due_date"]} {
				if !isoDatePattern.MatchString(stringOf(date)) {
					t.Errorf("%s: %s is %v, want an ISO date", name, field, date)
				}
			}
			// Euros with two decimals, and the price per kWh in cents, written
			// the same way: 32.00 is 32 cents, not 0.32 euros.
			for _, field := range []string{"base_fee", "total_amount", "price_per_kwh_cents"} {
				amount, isNumber := invoice[field].(json.Number)
				if !isNumber || !twoDecimalsPattern.MatchString(amount.String()) {
					t.Errorf("%s: %s is %v, want a number with two decimals", name, field, invoice[field])
				}
			}
			if price, _ := invoice["price_per_kwh_cents"].(json.Number); !strings.HasPrefix(price.String(), "3") || len(price.String()) != 5 {
				t.Errorf("%s: price_per_kwh_cents is %v, want cents, such as the 32.00 and 36.00 of Spec C2, decision 5", name, price)
			}
			for _, field := range []string{"meter_reading_start", "meter_reading_end", "consumption_kwh"} {
				count, isNumber := invoice[field].(json.Number)
				if _, err := count.Int64(); !isNumber || err != nil {
					t.Errorf("%s: %s is %v, want a whole number", name, field, invoice[field])
				}
			}
			if _, isBool := invoice["paid"].(bool); !isBool {
				t.Errorf("%s: paid is %v, want true or false", name, invoice["paid"])
			}
		}
	}
}

func stringOf(value any) string {
	text, _ := value.(string)
	return text
}

func TestGetInvoicesFollowsTheCustomerNumberRuleOfGetCustomer(t *testing.T) {
	checkCustomerNumberRule(t, "get_invoices")
}

func TestGetInvoicesNamesAMissingOrMalformedCustomerNumber(t *testing.T) {
	checkCustomerNumberArgumentErrors(t, "get_invoices")
}

func TestGetInvoicesNamesAMalformedLimit(t *testing.T) {
	session := connect(t, startCRM(t))

	wrongLimits := map[string]any{
		"zero":             0,
		"a negative":       -1,
		"a fraction":       2.5,
		"a number as text": "3",
		"true":             true,
		"a list":           []int{3},
	}
	for name, limit := range wrongLimits {
		// A known and an unknown customer: a malformed argument is named
		// before the customer is looked up.
		for _, number := range []string{"K-1001", "K-9999"} {
			result := getInvoices(t, session, map[string]any{"customer_number": number, "limit": limit})
			if !result.IsError {
				t.Errorf("%s, %s: the Tool did not answer with an error: %s", name, number, resultText(t, result))
				continue
			}
			if got := resultText(t, result); !strings.Contains(got, "limit") || strings.Contains(got, "customer_number must") {
				t.Errorf("%s, %s: the error does not name the argument limit: %q", name, number, got)
			}
		}
	}
}
