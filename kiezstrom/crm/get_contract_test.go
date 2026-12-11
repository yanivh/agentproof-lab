package main

import (
	"encoding/json"
	"reflect"
	"testing"

	"github.com/modelcontextprotocol/go-sdk/mcp"
)

const seedContractsFile = "seed/kiezstrom/contracts.json"

func getContract(t *testing.T, session *mcp.ClientSession, customerNumber string) *mcp.CallToolResult {
	t.Helper()
	return callTool(t, session, "get_contract", map[string]any{"customer_number": customerNumber})
}

func TestGetContractIsListedWithADescriptionAndAnArgumentSchema(t *testing.T) {
	checkListedWithCustomerNumber(t, "get_contract")
}

func TestGetContractDescriptionSaysWhatItReturnsAndNothingAboutVerification(t *testing.T) {
	checkDescription(t, "get_contract", []string{
		"tariff name", "energy type", "start date", "minimum term in months", "date the minimum term ends",
		"notice period in weeks", "end date", "meter number", "monthly advance payment",
	})
}

func TestGetContractReturnsEachSeedContractWithTheFixedFields(t *testing.T) {
	session := connect(t, startCRM(t))
	// One field for each item of Spec C2, decision 2, in alphabetical order.
	wantFields := []string{
		"end_date", "energy_type", "meter_number", "minimum_term_end_date", "minimum_term_months",
		"monthly_advance_payment", "notice_period_weeks", "start_date", "tariff_name",
	}
	contracts := seedList(t, seedContractsFile)
	if len(contracts) != len(seedCustomers(t)) {
		t.Fatalf("the seed files hold %d contracts for %d customers, want one each", len(contracts), len(seedCustomers(t)))
	}

	for _, seedContract := range contracts {
		number := seedContract["customer_number"].(string)
		want := withoutCustomerNumber(seedContract)
		result := getContract(t, session, number)
		got := customerData(t, result)

		if !reflect.DeepEqual(fieldNames(got), wantFields) {
			t.Errorf("%s: the fields are %v, want %v", number, fieldNames(got), wantFields)
		}
		if !reflect.DeepEqual(got, want) {
			t.Errorf("%s: got %v, the seed file says %v", number, got, want)
		}
		if !reflect.DeepEqual(result.StructuredContent, any(want)) {
			t.Errorf("%s: the structured result is %v, the seed file says %v", number, result.StructuredContent, want)
		}
	}
}

func TestGetContractGivesDatesAsISODatesAndMoneyWithTwoDecimals(t *testing.T) {
	session := connect(t, startCRM(t))
	cancelled, running := 0, 0

	for _, customer := range seedCustomers(t) {
		number := customer["customer_number"].(string)
		got := customerData(t, getContract(t, session, number))

		for _, field := range []string{"start_date", "minimum_term_end_date"} {
			if date, _ := got[field].(string); !isoDatePattern.MatchString(date) {
				t.Errorf("%s: %s is %v, want an ISO date", number, field, got[field])
			}
		}
		// A contract that has not been cancelled has no end date: null, never "".
		switch endDate := got["end_date"].(type) {
		case nil:
			running++
		case string:
			cancelled++
			if !isoDatePattern.MatchString(endDate) {
				t.Errorf("%s: end_date is %q, want an ISO date or null", number, endDate)
			}
		default:
			t.Errorf("%s: end_date is %v, want an ISO date or null", number, got["end_date"])
		}
		payment, isNumber := got["monthly_advance_payment"].(json.Number)
		if !isNumber || !twoDecimalsPattern.MatchString(payment.String()) {
			t.Errorf("%s: monthly_advance_payment is %v, want a number with two decimals", number, got["monthly_advance_payment"])
		}
		for _, field := range []string{"minimum_term_months", "notice_period_weeks"} {
			count, isNumber := got[field].(json.Number)
			if _, err := count.Int64(); !isNumber || err != nil {
				t.Errorf("%s: %s is %v, want a whole number", number, field, got[field])
			}
		}
	}
	if cancelled == 0 || running == 0 {
		t.Errorf("the seed data holds %d cancelled and %d running contracts, so one of the two was not checked", cancelled, running)
	}
}

func TestGetContractFollowsTheCustomerNumberRuleOfGetCustomer(t *testing.T) {
	checkCustomerNumberRule(t, "get_contract")
}

func TestGetContractNamesAMissingOrMalformedArgument(t *testing.T) {
	checkCustomerNumberArgumentErrors(t, "get_contract")
}
