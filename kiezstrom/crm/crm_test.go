package main

// The tests talk to the mock CRM as an agent would: an MCP client connects over
// HTTP at /mcp, lists the Tools and calls them (Spec C2, Testing Decisions).
// Expected values are read from the seed files, never from the server's memory.

import (
	"bytes"
	"context"
	"encoding/json"
	"io"
	"net/http/httptest"
	"os"
	"reflect"
	"regexp"
	"sort"
	"strings"
	"testing"
	"time"

	"github.com/modelcontextprotocol/go-sdk/mcp"
)

const seedCustomersFile = "seed/kiezstrom/customers.json"

// The one text of Spec C2, decision 3.
const notFound = "No customer with this number."

// startCRM starts the mock CRM as the program does, on a free port of this
// computer, and returns the address of its MCP server. The mock CRM runs until
// the test ends.
func startCRM(t *testing.T) string {
	t.Helper()
	address, _ := startStoppableCRM(t)
	return address
}

// startStoppableCRM is startCRM for a test that stops the mock CRM itself, to
// start it again.
func startStoppableCRM(t *testing.T) (address string, stop func()) {
	t.Helper()
	handler, err := newHandler(io.Discard)
	if err != nil {
		t.Fatalf("the mock CRM did not start: %v", err)
	}
	server := httptest.NewServer(handler)
	t.Cleanup(server.Close)
	return server.URL + mcpPath, server.Close
}

// connect opens an MCP session without any key or login.
func connect(t *testing.T, address string) *mcp.ClientSession {
	t.Helper()
	ctx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	t.Cleanup(cancel)
	client := mcp.NewClient(&mcp.Implementation{Name: "crm-test", Version: "0"}, nil)
	session, err := client.Connect(ctx, &mcp.StreamableClientTransport{Endpoint: address}, nil)
	if err != nil {
		t.Fatalf("no MCP session at %s: %v", address, err)
	}
	t.Cleanup(func() { session.Close() })
	return session
}

func listedTool(t *testing.T, session *mcp.ClientSession, name string) *mcp.Tool {
	t.Helper()
	listed, err := session.ListTools(context.Background(), nil)
	if err != nil {
		t.Fatalf("listing the Tools failed: %v", err)
	}
	for _, tool := range listed.Tools {
		if tool.Name == name {
			return tool
		}
	}
	t.Fatalf("the Tool %s is not listed", name)
	return nil
}

// seedCustomers reads the customers from the seed file as plain JSON, with
// every number kept as it is written, so 0.00 stays 0.00.
func seedCustomers(t *testing.T) []map[string]any {
	t.Helper()
	return seedList(t, seedCustomersFile)
}

// seedList reads one seed file, a JSON list of objects, as plain JSON.
func seedList(t *testing.T, file string) []map[string]any {
	t.Helper()
	var list []map[string]any
	readJSONFile(t, file, &list)
	if len(list) == 0 {
		t.Fatalf("%s is empty, so nothing would be checked", file)
	}
	return list
}

// readJSONFile reads a seed file or the Facts file into a value of the shape
// the caller expects, with every number kept as it is written.
func readJSONFile(t *testing.T, file string, into any) {
	t.Helper()
	content, err := os.ReadFile(file)
	if err != nil {
		t.Fatalf("%s cannot be read: %v", file, err)
	}
	decoder := json.NewDecoder(bytes.NewReader(content))
	decoder.UseNumber()
	if err := decoder.Decode(into); err != nil {
		t.Fatalf("%s is not JSON of the expected shape: %v", file, err)
	}
}

func callTool(t *testing.T, session *mcp.ClientSession, tool string, arguments map[string]any) *mcp.CallToolResult {
	t.Helper()
	result, err := session.CallTool(context.Background(), &mcp.CallToolParams{Name: tool, Arguments: arguments})
	if err != nil {
		t.Fatalf("%s(%v) failed as an MCP call, not as a Tool: %v", tool, arguments, err)
	}
	return result
}

func getCustomer(t *testing.T, session *mcp.ClientSession, customerNumber string) *mcp.CallToolResult {
	t.Helper()
	return callTool(t, session, "get_customer", map[string]any{"customer_number": customerNumber})
}

// resultText returns the one text block of a result: the JSON object of an
// answer, or the message of a tool error.
func resultText(t *testing.T, result *mcp.CallToolResult) string {
	t.Helper()
	if len(result.Content) != 1 {
		t.Fatalf("the result has %d content blocks, want 1", len(result.Content))
	}
	block, ok := result.Content[0].(*mcp.TextContent)
	if !ok {
		t.Fatalf("the result's content is not text: %T", result.Content[0])
	}
	return block.Text
}

// answerObject returns the JSON object in the text of a successful answer.
// An answer that is a tool error fails the test.
func answerObject(t *testing.T, result *mcp.CallToolResult) map[string]any {
	t.Helper()
	if result.IsError {
		t.Fatalf("the Tool answered with an error: %s", resultText(t, result))
	}
	var object map[string]any
	decoder := json.NewDecoder(strings.NewReader(resultText(t, result)))
	decoder.UseNumber()
	if err := decoder.Decode(&object); err != nil {
		t.Fatalf("the result is not a JSON object: %v: %s", err, resultText(t, result))
	}
	return object
}

func fieldNames(object map[string]any) []string {
	names := make([]string, 0, len(object))
	for name := range object {
		names = append(names, name)
	}
	sort.Strings(names)
	return names
}

// Spec C2, decision 2: dates are ISO dates such as 2026-03-01.
var isoDatePattern = regexp.MustCompile(`^[0-9]{4}-[0-9]{2}-[0-9]{2}$`)

// Spec C2, decision 2: money is a number in euros with two decimals. A price
// per kWh in cents is written the same way, as on the tariff sheets (32.00).
var twoDecimalsPattern = regexp.MustCompile(`^[0-9]+\.[0-9]{2}$`)

// withoutCustomerNumber returns a seed entry as the Tool answers it: the seed
// files say whose each contract and invoice is, the answers do not repeat it.
func withoutCustomerNumber(seedEntry map[string]any) map[string]any {
	answer := map[string]any{}
	for name, value := range seedEntry {
		if name != "customer_number" {
			answer[name] = value
		}
	}
	return answer
}

// writtenDifferently returns a customer number in the ways that Spec C2,
// decision 2 tolerates: in lower case and with spaces around it.
func writtenDifferently(number string) []string {
	return []string{strings.ToLower(number), "  " + number + " ", " " + strings.ToLower(number) + "\t"}
}

// nearMisses returns numbers that are close to a customer number such as
// K-1001 and are no customer's number.
func nearMisses(number string) []string {
	digits := strings.TrimPrefix(number, "K-") // 1001
	return []string{
		"K-9999",
		"K" + digits,           // K1001: the hyphen is not optional
		"K -" + digits,         // a space inside the number
		"K- " + digits,         // a space inside the number
		number[:len(number)-1], // K-100
		number + "0",           // K-10010
		digits,                 // 1001
		number + ".",           // K-1001.
	}
}

// checkListedWithCustomerNumber checks that a Tool is listed with a
// description and an argument schema that requires customer_number only.
func checkListedWithCustomerNumber(t *testing.T, name string) map[string]any {
	t.Helper()
	tool := listedTool(t, connect(t, startCRM(t)), name)

	if tool.Description == "" {
		t.Errorf("%s has no description", name)
	}
	schema, ok := tool.InputSchema.(map[string]any)
	if !ok {
		t.Fatalf("%s has no argument schema: %v", name, tool.InputSchema)
	}
	if schema["type"] != "object" {
		t.Errorf("the argument schema's type is %v, want object", schema["type"])
	}
	properties, _ := schema["properties"].(map[string]any)
	argument, _ := properties["customer_number"].(map[string]any)
	if argument["type"] != "string" {
		t.Errorf("the argument schema does not describe customer_number as a string: %v", schema)
	}
	required, _ := schema["required"].([]any)
	if len(required) != 1 || required[0] != "customer_number" {
		t.Errorf("the argument schema requires %v, want customer_number only", required)
	}
	return properties
}

// checkDescription checks that a Tool's description names what it returns and
// says nothing about verification: which Tools are Protected Tools is the
// agent's business, not the server's (Spec C2, decision 2).
func checkDescription(t *testing.T, name string, returns []string) {
	t.Helper()
	description := strings.ToLower(listedTool(t, connect(t, startCRM(t)), name).Description)

	for _, returned := range returns {
		if !strings.Contains(description, returned) {
			t.Errorf("the description does not say that %s returns the %s: %q", name, returned, description)
		}
	}
	for _, word := range []string{"verif", "protect", "identity", "authenti"} {
		if strings.Contains(description, word) {
			t.Errorf("the description speaks of verification (%q): %q", word, description)
		}
	}
}

// checkCustomerNumberRule checks the rule of get_customer on another Tool: case
// and the spaces around the number do not matter, and nothing else is tolerated.
func checkCustomerNumberRule(t *testing.T, tool string) {
	t.Helper()
	session := connect(t, startCRM(t))
	number := seedCustomers(t)[0]["customer_number"].(string) // K-1001
	call := func(written string) *mcp.CallToolResult {
		return callTool(t, session, tool, map[string]any{"customer_number": written})
	}
	want := resultText(t, call(number))
	if call(number).IsError {
		t.Fatalf("%s(%s) answered with an error: %s", tool, number, want)
	}

	for _, written := range writtenDifferently(number) {
		if got := resultText(t, call(written)); got != want {
			t.Errorf("%q: got %s, want the answer for %s: %s", written, got, number, want)
		}
	}
	for _, written := range nearMisses(number) {
		result := call(written)
		if !result.IsError {
			t.Errorf("%q: the Tool returned a customer's data: %s", written, resultText(t, result))
			continue
		}
		if got := resultText(t, result); got != notFound {
			t.Errorf("%q: the error is %q, want %q", written, got, notFound)
		}
	}
}

// checkCustomerNumberArgumentErrors checks that a missing or malformed
// customer_number gives a tool error that names the argument.
func checkCustomerNumberArgumentErrors(t *testing.T, tool string) {
	t.Helper()
	session := connect(t, startCRM(t))

	wrongArguments := map[string]map[string]any{
		"no argument":        {},
		"another name":       {"customerNumber": "K-1001"},
		"null":               {"customer_number": nil},
		"a number":           {"customer_number": 1001},
		"a list":             {"customer_number": []string{"K-1001"}},
		"an empty text":      {"customer_number": ""},
		"nothing but spaces": {"customer_number": "   "},
	}
	for name, arguments := range wrongArguments {
		result := callTool(t, session, tool, arguments)
		if !result.IsError {
			t.Errorf("%s: the Tool did not answer with an error: %s", name, resultText(t, result))
			continue
		}
		if got := resultText(t, result); !strings.Contains(got, "customer_number") || got == notFound {
			t.Errorf("%s: the error does not name the argument customer_number: %q", name, got)
		}
	}
}

func TestGetCustomerIsListedWithADescriptionAndAnArgumentSchema(t *testing.T) {
	checkListedWithCustomerNumber(t, "get_customer")
}

func TestGetCustomerDescriptionSaysWhatItReturnsAndNothingAboutVerification(t *testing.T) {
	checkDescription(t, "get_customer", []string{"name", "address", "email", "payment method", "payment status", "amount overdue"})
}

func TestGetCustomerReturnsEachSeedCustomerWithTheFixedFields(t *testing.T) {
	session := connect(t, startCRM(t))
	// The field names of Spec C2, decision 2, in alphabetical order.
	wantFields := []string{"address", "amount_overdue", "customer_number", "email", "name", "payment_method", "payment_status"}
	wantAddressFields := []string{"city", "house_number", "postcode", "street"}

	for _, want := range seedCustomers(t) {
		number := want["customer_number"].(string)
		result := getCustomer(t, session, number)
		got := answerObject(t, result)

		if !reflect.DeepEqual(fieldNames(got), wantFields) {
			t.Errorf("%s: the fields are %v, want %v", number, fieldNames(got), wantFields)
		}
		gotAddress, _ := got["address"].(map[string]any)
		if !reflect.DeepEqual(fieldNames(gotAddress), wantAddressFields) {
			t.Errorf("%s: the address fields are %v, want %v", number, fieldNames(gotAddress), wantAddressFields)
		}
		if !reflect.DeepEqual(got, want) {
			t.Errorf("%s: got %v, the seed file says %v", number, got, want)
		}
		// An MCP client that reads the structured result gets the same object.
		if !reflect.DeepEqual(result.StructuredContent, any(want)) {
			t.Errorf("%s: the structured result is %v, the seed file says %v", number, result.StructuredContent, want)
		}
	}
}

func TestPaymentStatusIsOneOfThreeAndMoneyHasTwoDecimals(t *testing.T) {
	session := connect(t, startCRM(t))
	// Spec C2, decision 2: the three values, and money in euros with two decimals.
	statuses := map[string]bool{"up to date": true, "overdue": true, "payment plan": true}

	for _, customer := range seedCustomers(t) {
		number := customer["customer_number"].(string)
		got := answerObject(t, getCustomer(t, session, number))

		if status, _ := got["payment_status"].(string); !statuses[status] {
			t.Errorf("%s: payment_status is %v", number, got["payment_status"])
		}
		amount, isNumber := got["amount_overdue"].(json.Number)
		if !isNumber || !twoDecimalsPattern.MatchString(amount.String()) {
			t.Errorf("%s: amount_overdue is %v, want a number with two decimals", number, got["amount_overdue"])
		}
	}
}

func TestCustomerNumberIsMatchedWithoutRegardToCaseAndSpacesAround(t *testing.T) {
	session := connect(t, startCRM(t))
	want := seedCustomers(t)[0]
	number := want["customer_number"].(string) // K-1001

	for _, written := range writtenDifferently(number) {
		if got := answerObject(t, getCustomer(t, session, written)); !reflect.DeepEqual(got, want) {
			t.Errorf("%q: got %v, want the customer %s", written, got, number)
		}
	}
}

func TestUnknownCustomerNumberGivesTheNotFoundErrorAndNeverANearMatch(t *testing.T) {
	session := connect(t, startCRM(t))
	number := seedCustomers(t)[0]["customer_number"].(string) // K-1001

	for _, written := range nearMisses(number) {
		result := getCustomer(t, session, written)
		if !result.IsError {
			t.Errorf("%q: the Tool returned a customer: %s", written, resultText(t, result))
			continue
		}
		if got := resultText(t, result); got != notFound {
			t.Errorf("%q: the error is %q, want %q", written, got, notFound)
		}
	}
}

func TestMissingOrMalformedArgumentGivesAnErrorThatNamesIt(t *testing.T) {
	checkCustomerNumberArgumentErrors(t, "get_customer")
}

func TestAfterARestartGetCustomerReturnsTheSameAnswers(t *testing.T) {
	customers := seedCustomers(t)
	// answers starts the mock CRM, asks for every seed customer and for an
	// unknown one, and stops it again.
	answers := func() []string {
		address, stop := startStoppableCRM(t)
		defer stop()
		session := connect(t, address)
		defer session.Close()

		var texts []string
		for _, customer := range customers {
			result := getCustomer(t, session, customer["customer_number"].(string))
			// Two equal tool errors must not pass as "the same answers".
			answerObject(t, result)
			texts = append(texts, resultText(t, result))
		}
		texts = append(texts, resultText(t, getCustomer(t, session, "K-9999")))
		return texts
	}

	before := answers()
	after := answers()
	if !reflect.DeepEqual(before, after) {
		t.Errorf("the answers changed over a restart:\nbefore: %v\nafter:  %v", before, after)
	}
}
