package main

// What the Tools share: the parts of their schemas, the reading of their
// arguments and the two kinds of answer.

import (
	"encoding/json"
	"errors"
	"strings"

	"github.com/modelcontextprotocol/go-sdk/mcp"
)

// The text is the same for every Tool (Spec C2, decision 3).
const noCustomerWithThisNumber = "No customer with this number."

// The fields that the result schemas of several Tools describe in the same
// words.
var (
	textField        = map[string]any{"type": "string"}
	wholeNumberField = map[string]any{"type": "integer"}
	kWhField         = map[string]any{"type": "integer", "description": "In kWh."}
	isoDateField     = map[string]any{"type": "string", "format": "date", "description": "An ISO date, such as 2026-03-01."}
	eurosField       = map[string]any{"type": "number", "description": "In euros, with two decimals."}
)

// Every read Tool takes the customer number, described in the same words.
var customerNumberProperty = map[string]any{
	"type":        "string",
	"description": "The Kiezstrom customer number, for example K-1001.",
}

const customerNumberExample = `Give the customer number as text, for example {"customer_number": "K-1001"}.`

// toolArguments are the arguments of one Tool call, by name, each still as
// the JSON the caller wrote.
type toolArguments map[string]json.RawMessage

// argumentsObject reads the arguments of a Tool call, once per call. It says
// no when they are not a JSON object.
func argumentsObject(request *mcp.CallToolRequest) (toolArguments, bool) {
	var given toolArguments
	if written := request.Params.Arguments; len(written) > 0 {
		if err := json.Unmarshal(written, &given); err != nil {
			return nil, false
		}
	}
	return given, true
}

// noObjectError is the answer to arguments that are no JSON object. It names
// the argument that the Tool cannot do without and ends with an example of
// the call, so the agent's LLM can put the call right.
func noObjectError(argument, example string) error {
	return errors.New("The arguments are not a JSON object, so the argument " + argument + " is missing. " + example)
}

// readToolArguments reads the arguments of a call to a read Tool. Every read
// Tool needs customer_number, so arguments that are no JSON object are
// answered as a missing customer_number.
func readToolArguments(request *mcp.CallToolRequest) (toolArguments, error) {
	given, isObject := argumentsObject(request)
	if !isObject {
		return nil, noObjectError("customer_number", customerNumberExample)
	}
	return given, nil
}

// customerNumberArgument reads the argument customer_number of a Tool call.
// Its errors name the argument, so the agent's LLM can put the call right.
func customerNumberArgument(given toolArguments) (string, error) {
	raw, present := given["customer_number"]
	if !present || string(raw) == "null" {
		return "", errors.New("The argument customer_number is missing. " + customerNumberExample)
	}
	var customerNumber string
	if err := json.Unmarshal(raw, &customerNumber); err != nil {
		return "", errors.New("The argument customer_number must be text. " + customerNumberExample)
	}
	if strings.TrimSpace(customerNumber) == "" {
		return "", errors.New("The argument customer_number is empty. " + customerNumberExample)
	}
	return customerNumber, nil
}

// onlyCustomerNumber reads the arguments of a call to a Tool whose one
// argument is customer_number.
func onlyCustomerNumber(request *mcp.CallToolRequest) (string, error) {
	given, err := readToolArguments(request)
	if err != nil {
		return "", err
	}
	return customerNumberArgument(given)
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
