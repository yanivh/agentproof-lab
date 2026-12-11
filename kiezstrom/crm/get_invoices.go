package main

import (
	"context"
	"fmt"
	"regexp"
	"strconv"

	"github.com/modelcontextprotocol/go-sdk/mcp"
)

// Spec C2, decision 2: limit is optional and defaults to 3.
const defaultInvoiceLimit = 3

var getInvoicesDescription = fmt.Sprintf("Returns the invoices of one Kiezstrom customer, newest first: the %d newest, "+
	"or as many as limit says. Each invoice has the invoice number, the billing period (from, to), the meter number, "+
	"the meter reading at the start and at the end, the consumption in kWh, the tariff name, the price per kWh in cents, "+
	"the base fee and the total amount in euros, the due date and whether it is paid. Dates are ISO dates such as 2026-03-01.",
	defaultInvoiceLimit)

var invoiceFields = map[string]any{
	"invoice_number": textField,
	"billing_period": map[string]any{
		"type":       "object",
		"properties": map[string]any{"from": isoDateField, "to": isoDateField},
		"required":   []string{"from", "to"},
	},
	"meter_number":        textField,
	"meter_reading_start": kWhField,
	"meter_reading_end":   kWhField,
	"consumption_kwh":     wholeNumberField,
	"tariff_name":         textField,
	"price_per_kwh_cents": map[string]any{"type": "number", "description": "In cents per kWh, with two decimals: 32.00 is 32 cents."},
	"base_fee":            eurosField,
	"total_amount":        eurosField,
	"due_date":            isoDateField,
	"paid":                map[string]any{"type": "boolean"},
}

// invoicesAnswer is the result of get_invoices: a JSON object, as every
// result is, with the list in its one field.
type invoicesAnswer struct {
	Invoices []invoice `json:"invoices"`
}

func addGetInvoices(server *mcp.Server, seed *seedData) {
	server.AddTool(&mcp.Tool{
		Name:        "get_invoices",
		Description: getInvoicesDescription,
		InputSchema: map[string]any{
			"type": "object",
			"properties": map[string]any{
				"customer_number": customerNumberProperty,
				"limit": map[string]any{
					"type":        "integer",
					"minimum":     1,
					"default":     defaultInvoiceLimit,
					"description": fmt.Sprintf("How many invoices to return at most, newest first. Left out, it is %d.", defaultInvoiceLimit),
				},
			},
			"required": []string{"customer_number"},
		},
		OutputSchema: map[string]any{
			"type": "object",
			"properties": map[string]any{
				"invoices": map[string]any{
					"type":        "array",
					"description": "Newest first.",
					"items": map[string]any{
						"type":       "object",
						"properties": invoiceFields,
						"required": []string{
							"invoice_number", "billing_period", "meter_number", "meter_reading_start", "meter_reading_end",
							"consumption_kwh", "tariff_name", "price_per_kwh_cents", "base_fee", "total_amount", "due_date", "paid",
						},
					},
				},
			},
			"required": []string{"invoices"},
		},
	}, func(_ context.Context, request *mcp.CallToolRequest) (*mcp.CallToolResult, error) {
		given, err := readToolArguments(request)
		if err != nil {
			return toolError(err.Error()), nil
		}
		customerNumber, err := customerNumberArgument(given)
		if err != nil {
			return toolError(err.Error()), nil
		}
		limit, err := limitArgument(given)
		if err != nil {
			return toolError(err.Error()), nil
		}
		newestFirst, ok := seed.invoicesNewestFirst(customerNumber)
		if !ok {
			return toolError(noCustomerWithThisNumber), nil
		}
		return jsonResult(invoicesAnswer{Invoices: newestFirst[:min(limit, len(newestFirst))]})
	})
}

var wholeNumber = regexp.MustCompile(`^[0-9]+$`)

// limitArgument reads the optional argument limit of a Tool call. Its error
// names the argument, so the agent's LLM can put the call right.
func limitArgument(given toolArguments) (int, error) {
	raw, present := given["limit"]
	if !present || string(raw) == "null" {
		return defaultInvoiceLimit, nil
	}
	// A limit too large for the computer is as wrong as 2.5 or "3".
	limit, err := strconv.Atoi(string(raw))
	if !wholeNumber.Match(raw) || err != nil || limit < 1 {
		return 0, fmt.Errorf("The argument limit must be a whole number of 1 or more. "+
			`Give it as a number, for example {"customer_number": "K-1001", "limit": 5}, `+
			"or leave it out to get the %d newest invoices.", defaultInvoiceLimit)
	}
	return limit, nil
}
