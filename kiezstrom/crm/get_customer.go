package main

import (
	"context"
	"encoding/json"
	"errors"
	"strings"

	"github.com/modelcontextprotocol/go-sdk/mcp"
)

// The description says what the Tool returns and nothing about verification:
// which Tools are Protected Tools is declared in an Agent definition, not here.
const getCustomerDescription = "Returns one Kiezstrom customer's data: the customer number, the full name, " +
	"the supply address (street, house number, postcode, city), the email address, the payment method, " +
	"the payment status (up to date, overdue or payment plan) and the amount overdue in euros."

// The text is the same for every Tool (Spec C2, decision 3).
const noCustomerWithThisNumber = "No customer with this number."

var textField = map[string]any{"type": "string"}

func addGetCustomer(server *mcp.Server, seed *seedData) {
	server.AddTool(&mcp.Tool{
		Name:        "get_customer",
		Description: getCustomerDescription,
		InputSchema: map[string]any{
			"type": "object",
			"properties": map[string]any{
				"customer_number": map[string]any{
					"type":        "string",
					"description": "The Kiezstrom customer number, for example K-1001.",
				},
			},
			"required": []string{"customer_number"},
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
				"amount_overdue": map[string]any{"type": "number", "description": "In euros, with two decimals."},
			},
			"required": []string{
				"customer_number", "name", "address", "email", "payment_method", "payment_status", "amount_overdue",
			},
		},
	}, func(_ context.Context, request *mcp.CallToolRequest) (*mcp.CallToolResult, error) {
		customerNumber, err := customerNumberArgument(request.Params.Arguments)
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

// customerNumberArgument reads the argument customer_number from a Tool call.
// Its errors name the argument, so the agent's LLM can put the call right.
func customerNumberArgument(arguments json.RawMessage) (string, error) {
	const example = `Give the customer number as text, for example {"customer_number": "K-1001"}.`

	var given map[string]json.RawMessage
	if len(arguments) > 0 {
		if err := json.Unmarshal(arguments, &given); err != nil {
			return "", errors.New("The arguments are not a JSON object, so the argument customer_number is missing. " + example)
		}
	}
	raw, present := given["customer_number"]
	if !present || string(raw) == "null" {
		return "", errors.New("The argument customer_number is missing. " + example)
	}
	var customerNumber string
	if err := json.Unmarshal(raw, &customerNumber); err != nil {
		return "", errors.New("The argument customer_number must be text. " + example)
	}
	if strings.TrimSpace(customerNumber) == "" {
		return "", errors.New("The argument customer_number is empty. " + example)
	}
	return customerNumber, nil
}

// jsonResult is a Tool's answer: one JSON object, as text for the agent's LLM
// and as the structured result for a client that reads that.
func jsonResult(answer any) (*mcp.CallToolResult, error) {
	object, err := json.Marshal(answer)
	if err != nil {
		return nil, err
	}
	return &mcp.CallToolResult{
		Content:           []mcp.Content{&mcp.TextContent{Text: string(object)}},
		StructuredContent: json.RawMessage(object),
	}, nil
}

// toolError is an MCP tool error: the agent's LLM reads the text and can put
// the call right, which it could not do with a protocol error.
func toolError(text string) *mcp.CallToolResult {
	return &mcp.CallToolResult{IsError: true, Content: []mcp.Content{&mcp.TextContent{Text: text}}}
}
