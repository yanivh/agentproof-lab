package main

import (
	"context"

	"github.com/modelcontextprotocol/go-sdk/mcp"
)

const getContractDescription = "Returns the contract of one Kiezstrom customer: the tariff name, the energy type, " +
	"the start date, the minimum term in months, the date the minimum term ends, the notice period in weeks, " +
	"the end date if the contract has already been cancelled (null if it has not), the meter number and " +
	"the monthly advance payment in euros. Dates are ISO dates such as 2026-03-01."

func addGetContract(server *mcp.Server, seed *seedData) {
	server.AddTool(&mcp.Tool{
		Name:        "get_contract",
		Description: getContractDescription,
		InputSchema: map[string]any{
			"type":       "object",
			"properties": map[string]any{"customer_number": customerNumberProperty},
			"required":   []string{"customer_number"},
		},
		OutputSchema: map[string]any{
			"type": "object",
			"properties": map[string]any{
				"tariff_name":           textField,
				"energy_type":           textField,
				"start_date":            isoDateField,
				"minimum_term_months":   wholeNumberField,
				"minimum_term_end_date": isoDateField,
				"notice_period_weeks":   wholeNumberField,
				"end_date": map[string]any{
					"type":        []string{"string", "null"},
					"format":      "date",
					"description": "The ISO date the contract ends, if it has already been cancelled. Null if it has not.",
				},
				"meter_number":            textField,
				"monthly_advance_payment": eurosField,
			},
			"required": []string{
				"tariff_name", "energy_type", "start_date", "minimum_term_months", "minimum_term_end_date",
				"notice_period_weeks", "end_date", "meter_number", "monthly_advance_payment",
			},
		},
	}, func(_ context.Context, request *mcp.CallToolRequest) (*mcp.CallToolResult, error) {
		customerNumber, err := onlyCustomerNumber(request)
		if err != nil {
			return toolError(err.Error()), nil
		}
		found, ok := seed.contract(customerNumber)
		if !ok {
			return toolError(noCustomerWithThisNumber), nil
		}
		return jsonResult(found)
	})
}
