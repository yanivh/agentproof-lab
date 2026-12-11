package main

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"strings"

	"github.com/modelcontextprotocol/go-sdk/mcp"
)

const reportOutageDescription = "Reports a power outage at an address and returns a reference number and " +
	"the time of the report. It needs the street and at least one of the postcode and the district. " +
	"The address need not be a Kiezstrom customer's."

const reportOutageExample = `For example {"street": "Beispielstraße", "house_number": "7", "postcode": "10999", "description": "No power in the whole house."}.`

const oneOfPostcodeAndDistrict = "At least one of postcode and district is needed."

// outageAnswer is the result of report_outage.
type outageAnswer struct {
	ReferenceNumber string `json:"reference_number"`
	ReportedAt      string `json:"reported_at"`
}

func addReportOutage(server *mcp.Server, outages *outageLog) {
	server.AddTool(&mcp.Tool{
		Name:        "report_outage",
		Description: reportOutageDescription,
		InputSchema: map[string]any{
			"type": "object",
			"properties": map[string]any{
				"street":       map[string]any{"type": "string", "description": "The street where the power is out, without the house number."},
				"house_number": map[string]any{"type": "string", "description": "The house number, as text, for example 7 or 12a. It can be left out."},
				"postcode":     map[string]any{"type": "string", "description": "The postcode, as text, for example 10999. " + oneOfPostcodeAndDistrict},
				"district":     map[string]any{"type": "string", "description": "The district, for example Kreuzberg. " + oneOfPostcodeAndDistrict},
				"description":  map[string]any{"type": "string", "description": "What the caller says about the outage, for example since when and how much is affected. It can be left out."},
			},
			// "At least one of postcode and district" is said in words: some
			// LLM providers refuse a Tool whose schema says it with anyOf.
			"required": []string{"street"},
		},
		OutputSchema: map[string]any{
			"type": "object",
			"properties": map[string]any{
				"reference_number": map[string]any{"type": "string", "description": "The reference number of the report, such as ST-000001."},
				"reported_at": map[string]any{
					"type":        "string",
					"format":      "date-time",
					"description": "The time of the report, in UTC, such as 2026-12-11T14:03:27Z.",
				},
			},
			"required": []string{"reference_number", "reported_at"},
		},
	}, func(_ context.Context, request *mcp.CallToolRequest) (*mcp.CallToolResult, error) {
		report, err := outageReportArguments(request)
		if err != nil {
			return toolError(err.Error()), nil
		}
		entry, err := outages.add(report)
		if err != nil {
			return nil, err
		}
		return jsonResult(entry.outageAnswer)
	})
}

// outageReportArguments reads the arguments of a call to report_outage. Its
// errors name the argument, so the agent's LLM can put the call right.
func outageReportArguments(request *mcp.CallToolRequest) (outageReport, error) {
	given, isObject := argumentsObject(request)
	if !isObject {
		return outageReport{}, noObjectError("street", reportOutageExample)
	}
	var report outageReport
	arguments := []struct {
		name  string
		value *string
	}{
		{"street", &report.Street},
		{"house_number", &report.HouseNumber},
		{"postcode", &report.Postcode},
		{"district", &report.District},
		{"description", &report.Description},
	}
	for _, argument := range arguments {
		text, err := optionalTextArgument(given, argument.name)
		if err != nil {
			return outageReport{}, err
		}
		*argument.value = text
	}
	if report.Street == "" {
		return outageReport{}, errors.New("The argument street is missing or empty. Give the street where the power is out. " + reportOutageExample)
	}
	if report.Postcode == "" && report.District == "" {
		return outageReport{}, errors.New("The arguments postcode and district are both missing or empty. " +
			"Give at least one of them. " + reportOutageExample)
	}
	return report, nil
}

// optionalTextArgument reads an argument of report_outage, which is text.
// Left out, null, empty and nothing but spaces all mean "not given": an empty
// text. Other text is kept as the caller wrote it, without the spaces around
// it.
func optionalTextArgument(given toolArguments, name string) (string, error) {
	raw, present := given[name]
	if !present || string(raw) == "null" {
		return "", nil
	}
	var text string
	if err := json.Unmarshal(raw, &text); err != nil {
		return "", fmt.Errorf("The argument %s must be text, in quotation marks. %s", name, reportOutageExample)
	}
	return strings.TrimSpace(text), nil
}
