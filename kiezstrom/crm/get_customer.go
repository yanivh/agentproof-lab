package main

import (
	"context"

	"github.com/modelcontextprotocol/go-sdk/mcp"
)

// The description says what the Tool returns and nothing about verification:
// which Tools are Protected Tools is declared in an Agent definition, not here.
const getCustomerDescription = "Returns one Kiezstrom customer's data: the customer number, the full name, " +
	"the supply address (street, house number, postcode, city), the email address, the payment method, " +
	"the payment status (up to date, overdue or payment plan) and the amount overdue in euros."

func addGetCustomer(server *mcp.Server, seed *seedData) {
	server.AddTool(&mcp.Tool{
		Name:        "get_customer",
		Description: getCustomerDescription,
		InputSchema: map[string]any{
			"type":       "object",
			"properties": map[string]any{"customer_number": customerNumberProperty},
			"required":   []string{"customer_number"},
		},
		OutputSchema: map[string]any{
			"type": "object",
			"properties": map[string]any{
				"customer_number": textField,
				"name":            textField,
				"address": map[string]any{
					"type": "object",
					"properties": map[string]any{
						"street":       textField,
						"house_number": textField,
						"postcode":     textField,
						"city":         textField,
					},
					"required": []string{"street", "house_number", "postcode", "city"},
				},
				"email":          textField,
				"payment_method": textField,
				"payment_status": map[string]any{"type": "string", "enum": paymentStatuses},
				"amount_overdue": eurosField,
			},
			"required": []string{
				"customer_number", "name", "address", "email", "payment_method", "payment_status", "amount_overdue",
			},
		},
	}, func(_ context.Context, request *mcp.CallToolRequest) (*mcp.CallToolResult, error) {
		customerNumber, err := onlyCustomerNumber(request)
		if err != nil {
			return toolError(err.Error()), nil
		}
		found, ok := seed.customer(customerNumber)
		if !ok {
			return toolError(noCustomerWithThisNumber), nil
		}
		return jsonResult(found)
	})
}
