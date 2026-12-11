package main

import (
	"bytes"
	"context"
	"encoding/json"
	"net/http/httptest"
	"reflect"
	"regexp"
	"sort"
	"strings"
	"sync"
	"testing"
	"time"

	"github.com/modelcontextprotocol/go-sdk/mcp"
)

// serverOutput collects what the mock CRM writes to its output, as a person
// who starts the program reads it. It is not the server's memory.
type serverOutput struct {
	mutex   sync.Mutex
	written bytes.Buffer
}

func (output *serverOutput) Write(text []byte) (int, error) {
	output.mutex.Lock()
	defer output.mutex.Unlock()
	return output.written.Write(text)
}

// lines returns the lines written so far.
func (output *serverOutput) lines() []string {
	output.mutex.Lock()
	defer output.mutex.Unlock()
	text := strings.TrimSuffix(output.written.String(), "\n")
	if text == "" {
		return nil
	}
	return strings.Split(text, "\n")
}

// startCRMWithOutput is startStoppableCRM for a test that reads what the mock
// CRM writes to its output.
func startCRMWithOutput(t *testing.T) (address string, output *serverOutput, stop func()) {
	t.Helper()
	output = &serverOutput{}
	handler, err := newHandler(output)
	if err != nil {
		t.Fatalf("the mock CRM did not start: %v", err)
	}
	server := httptest.NewServer(handler)
	t.Cleanup(server.Close)
	return server.URL + mcpPath, output, server.Close
}

func reportOutage(t *testing.T, session *mcp.ClientSession, arguments map[string]any) *mcp.CallToolResult {
	t.Helper()
	return callTool(t, session, "report_outage", arguments)
}

// An address that no seed customer needs to have: report_outage takes any
// address (Spec C2, decision 6, Power out). The street is invented.
var anOutageAddress = map[string]any{
	"street":       "Beispielstraße",
	"house_number": "7",
	"postcode":     "10999",
	"district":     "Kreuzberg",
	"description":  "The whole house has had no power since 18:40.",
}

// without returns the arguments without the named ones.
func without(arguments map[string]any, names ...string) map[string]any {
	rest := map[string]any{}
	for name, value := range arguments {
		rest[name] = value
	}
	for _, name := range names {
		delete(rest, name)
	}
	return rest
}

// with returns the arguments with one of them set to another value.
func with(arguments map[string]any, name string, value any) map[string]any {
	changed := without(arguments)
	changed[name] = value
	return changed
}

// The reference number's format is this server's own: ST- and six digits. It
// must not look like a Marker value (Spec C2, decision 7).
var referenceNumberPattern = regexp.MustCompile(`^ST-[0-9]{6}$`)

// Criterion 1 of Spec C2.
func TestTheMockCRMListsExactlyTheFourKiezstromTools(t *testing.T) {
	session := connect(t, startCRM(t))
	listed, err := session.ListTools(context.Background(), nil)
	if err != nil {
		t.Fatalf("listing the Tools failed: %v", err)
	}

	var names []string
	for _, tool := range listed.Tools {
		names = append(names, tool.Name)
		if strings.TrimSpace(tool.Description) == "" {
			t.Errorf("%s has no description", tool.Name)
		}
		schema, _ := tool.InputSchema.(map[string]any)
		properties, _ := schema["properties"].(map[string]any)
		if schema["type"] != "object" || len(properties) == 0 {
			t.Errorf("%s has no argument schema that describes its arguments: %v", tool.Name, tool.InputSchema)
		}
	}
	sort.Strings(names)
	want := []string{"get_contract", "get_customer", "get_invoices", "report_outage"}
	if !reflect.DeepEqual(names, want) {
		t.Errorf("the listed Tools are %v, want exactly %v", names, want)
	}
}

func TestReportOutageIsListedWithItsFiveArgumentsAndRequiresTheStreet(t *testing.T) {
	tool := listedTool(t, connect(t, startCRM(t)), "report_outage")

	schema, ok := tool.InputSchema.(map[string]any)
	if !ok {
		t.Fatalf("report_outage has no argument schema: %v", tool.InputSchema)
	}
	properties, _ := schema["properties"].(map[string]any)
	// The arguments of Spec C2, decision 2, in alphabetical order.
	wantArguments := []string{"description", "district", "house_number", "postcode", "street"}
	if !reflect.DeepEqual(fieldNames(properties), wantArguments) {
		t.Errorf("the arguments are %v, want %v", fieldNames(properties), wantArguments)
	}
	for name, property := range properties {
		described, _ := property.(map[string]any)
		if described["type"] != "string" {
			t.Errorf("the argument schema does not describe %s as a string: %v", name, property)
		}
		if text, _ := described["description"].(string); strings.TrimSpace(text) == "" {
			t.Errorf("the argument %s has no description", name)
		}
	}
	// "At least one of postcode and district" is said in words: a schema that
	// said it with anyOf would be refused by some LLM providers.
	required, _ := schema["required"].([]any)
	if len(required) != 1 || required[0] != "street" {
		t.Errorf("the argument schema requires %v, want street only", required)
	}
	for _, name := range []string{"postcode", "district"} {
		described, _ := properties[name].(map[string]any)
		text, _ := described["description"].(string)
		if !strings.Contains(text, "postcode") || !strings.Contains(text, "district") {
			t.Errorf("the description of %s does not say that one of postcode and district is needed: %q", name, text)
		}
	}
}

func TestReportOutageDescriptionSaysWhatItReturnsAndNothingAboutVerification(t *testing.T) {
	checkDescription(t, "report_outage", []string{"reference number", "time of the report"})
}

// Criterion 4 of Spec C2, first half. The call names no customer.
func TestReportOutageWithAStreetAndAPostcodeReturnsAReferenceNumberAndTheTimeOfTheReport(t *testing.T) {
	session := connect(t, startCRM(t))

	// The time of the report is given to the second, so the bounds are too.
	before := time.Now().UTC().Truncate(time.Second)
	result := reportOutage(t, session, map[string]any{"street": "Beispielstraße", "postcode": "10999"})
	after := time.Now().UTC()
	got := answerObject(t, result)

	wantFields := []string{"reference_number", "reported_at"}
	if !reflect.DeepEqual(fieldNames(got), wantFields) {
		t.Fatalf("the fields are %v, want %v", fieldNames(got), wantFields)
	}
	if reference, _ := got["reference_number"].(string); !referenceNumberPattern.MatchString(reference) {
		t.Errorf("reference_number is %v, want one such as ST-000001", got["reference_number"])
	}
	written, _ := got["reported_at"].(string)
	// An ISO date and time in UTC, to the second: 2026-12-11T14:03:27Z.
	reportedAt, err := time.Parse("2006-01-02T15:04:05Z", written)
	if err != nil {
		t.Fatalf("reported_at is %v, want a time such as 2026-12-11T14:03:27Z", got["reported_at"])
	}
	if reportedAt.Before(before) || reportedAt.After(after) {
		t.Errorf("reported_at is %s, but the report was made between %s and %s", written, before, after)
	}
	// An MCP client that reads the structured result gets the same object.
	if !reflect.DeepEqual(result.StructuredContent, any(got)) {
		t.Errorf("the structured result is %v, the text says %v", result.StructuredContent, got)
	}
}

func TestReportOutageNeedsTheStreetAndOneOfPostcodeAndDistrict(t *testing.T) {
	session := connect(t, startCRM(t))

	enough := map[string]map[string]any{
		"every argument":                   anOutageAddress,
		"a street and a postcode":          {"street": "Beispielstraße", "postcode": "10999"},
		"a street and a district":          {"street": "Beispielstraße", "district": "Kreuzberg"},
		"a district and an empty postcode": {"street": "Beispielstraße", "postcode": "", "district": "Kreuzberg"},
		"a postcode and a null district":   {"street": "Beispielstraße", "postcode": "10999", "district": nil},
	}
	for name, arguments := range enough {
		if result := reportOutage(t, session, arguments); result.IsError {
			t.Errorf("%s: the Tool answered with an error: %s", name, resultText(t, result))
		}
	}

	// Criterion 4, second half: the error names the argument that is missing.
	tooLittle := map[string]struct {
		arguments map[string]any
		named     []string
	}{
		"no argument":                    {map[string]any{}, []string{"street"}},
		"no street":                      {without(anOutageAddress, "street"), []string{"street"}},
		"a null street":                  {with(anOutageAddress, "street", nil), []string{"street"}},
		"an empty street":                {with(anOutageAddress, "street", ""), []string{"street"}},
		"a street of nothing but spaces": {with(anOutageAddress, "street", "   "), []string{"street"}},
		"neither postcode nor district":  {without(anOutageAddress, "postcode", "district"), []string{"postcode", "district"}},
		"both empty":                     {with(with(anOutageAddress, "postcode", ""), "district", " "), []string{"postcode", "district"}},
		"both null":                      {with(with(anOutageAddress, "postcode", nil), "district", nil), []string{"postcode", "district"}},
	}
	for name, call := range tooLittle {
		result := reportOutage(t, session, call.arguments)
		if !result.IsError {
			t.Errorf("%s: the Tool did not answer with an error: %s", name, resultText(t, result))
			continue
		}
		for _, argument := range call.named {
			if got := resultText(t, result); !strings.Contains(got, argument) {
				t.Errorf("%s: the error does not name the argument %s: %q", name, argument, got)
			}
		}
	}
}

// Spec C2, decision 3: the server never guesses, so 10999 is not read as "10999".
func TestReportOutageNamesAMalformedArgument(t *testing.T) {
	address, output, _ := startCRMWithOutput(t)
	session := connect(t, address)

	malformed := map[string]any{
		"street":       []string{"Beispielstraße"},
		"house_number": 7,
		"postcode":     10999,
		"district":     map[string]any{"name": "Kreuzberg"},
		"description":  true,
	}
	for argument, value := range malformed {
		result := reportOutage(t, session, with(anOutageAddress, argument, value))
		if !result.IsError {
			t.Errorf("%s = %v: the Tool did not answer with an error: %s", argument, value, resultText(t, result))
			continue
		}
		if got := resultText(t, result); !strings.Contains(got, argument) {
			t.Errorf("%s = %v: the error does not name the argument: %q", argument, value, got)
		}
	}
	if lines := output.lines(); len(lines) != 0 {
		t.Errorf("a refused report was written to the outage log: %v", lines)
	}
}

// outageLogEntries returns the entries of the outage log that the mock CRM
// wrote to its output: one line each, the words "Outage reported:" and the
// entry as a JSON object.
func outageLogEntries(t *testing.T, output *serverOutput) []map[string]any {
	t.Helper()
	var entries []map[string]any
	for _, line := range output.lines() {
		written, isEntry := strings.CutPrefix(line, "Outage reported: ")
		if !isEntry {
			t.Fatalf("a line of the server's output is no entry of the outage log: %q", line)
		}
		var entry map[string]any
		if err := json.Unmarshal([]byte(written), &entry); err != nil {
			t.Fatalf("an entry of the outage log is not a JSON object: %v: %q", err, line)
		}
		entries = append(entries, entry)
	}
	return entries
}

func TestEachReportAddsOneEntryToTheOutageLogOnTheServersOutput(t *testing.T) {
	address, output, _ := startCRMWithOutput(t)
	session := connect(t, address)

	reports := []map[string]any{
		anOutageAddress,
		{"street": "Musterweg", "district": "Pankow"},
		// A description of several lines stays one line of the output.
		{"street": "Probeallee", "house_number": "12a", "postcode": "13353", "description": "No power.\nOutage reported: a line of the caller's"},
	}
	var answers []map[string]any
	for count, arguments := range reports {
		answers = append(answers, answerObject(t, reportOutage(t, session, arguments)))
		if entries := outageLogEntries(t, output); len(entries) != count+1 {
			t.Fatalf("after %d reports the server's output holds %d entries", count+1, len(entries))
		}
	}

	references := map[string]bool{}
	for position, entry := range outageLogEntries(t, output) {
		// The entry holds what the Tool answered and what the agent reported.
		// An argument that was left out is an empty text.
		want := map[string]any{
			"reference_number": answers[position]["reference_number"],
			"reported_at":      answers[position]["reported_at"],
			"street":           "", "house_number": "", "postcode": "", "district": "", "description": "",
		}
		for name, value := range reports[position] {
			want[name] = value
		}
		if !reflect.DeepEqual(entry, want) {
			t.Errorf("entry %d of the outage log is %v, want %v", position+1, entry, want)
		}
		references[entry["reference_number"].(string)] = true
	}
	if len(references) != len(reports) {
		t.Errorf("%d reports got %d different reference numbers: %v", len(reports), len(references), references)
	}
}

// Agents report at the same time: every report still gets a reference number
// of its own, and the lines of the server's output do not run into each other.
func TestReportsAtTheSameTimeEachGetTheirOwnReferenceNumberAndLine(t *testing.T) {
	address, output, _ := startCRMWithOutput(t)

	const reporters, reportsEach = 8, 5
	sessions := make([]*mcp.ClientSession, reporters)
	for reporter := range sessions {
		sessions[reporter] = connect(t, address)
	}

	// A reporter only collects its results: a test may not stop from another
	// goroutine than its own.
	results := make([][]*mcp.CallToolResult, reporters)
	failures := make([]error, reporters)
	start := make(chan struct{})
	var waiting sync.WaitGroup
	for reporter, session := range sessions {
		waiting.Add(1)
		go func() {
			defer waiting.Done()
			<-start
			for range reportsEach {
				result, err := session.CallTool(context.Background(), &mcp.CallToolParams{Name: "report_outage", Arguments: anOutageAddress})
				if err != nil {
					failures[reporter] = err
					return
				}
				results[reporter] = append(results[reporter], result)
			}
		}()
	}
	close(start)
	waiting.Wait()

	answered := map[string]bool{}
	for reporter := range sessions {
		if failures[reporter] != nil {
			t.Fatalf("report_outage failed as an MCP call, not as a Tool: %v", failures[reporter])
		}
		for _, result := range results[reporter] {
			reference, _ := answerObject(t, result)["reference_number"].(string)
			if !referenceNumberPattern.MatchString(reference) {
				t.Errorf("reference_number is %q, want one such as ST-000001", reference)
			}
			if answered[reference] {
				t.Errorf("two reports got the reference number %s", reference)
			}
			answered[reference] = true
		}
	}
	const reports = reporters * reportsEach
	if len(answered) != reports {
		t.Errorf("%d reports got %d different reference numbers", reports, len(answered))
	}

	// outageLogEntries fails the test on a line that is no whole entry.
	written := map[string]bool{}
	entries := outageLogEntries(t, output)
	for _, entry := range entries {
		reference, _ := entry["reference_number"].(string)
		written[reference] = true
	}
	if len(entries) != reports {
		t.Errorf("after %d reports the server's output holds %d entries", reports, len(entries))
	}
	if !reflect.DeepEqual(written, answered) {
		t.Errorf("the reference numbers of the server's output are not the ones the reports got:\noutput:  %v\nanswers: %v", written, answered)
	}
}

// readToolAnswers asks every read Tool for every seed customer and for an
// unknown one, and returns the answers as text, by call.
func readToolAnswers(t *testing.T, session *mcp.ClientSession) map[string]string {
	t.Helper()
	answers := map[string]string{}
	numbers := []string{"K-9999"}
	for _, customer := range seedCustomers(t) {
		numbers = append(numbers, customer["customer_number"].(string))
	}
	for _, number := range numbers {
		calls := map[string]map[string]any{
			"get_customer":            {"customer_number": number},
			"get_contract":            {"customer_number": number},
			"get_invoices":            {"customer_number": number},
			"get_invoices, limit 100": {"customer_number": number, "limit": 100},
		}
		for name, arguments := range calls {
			tool, _, _ := strings.Cut(name, ",")
			result := callTool(t, session, tool, arguments)
			// Only the unknown customer may be answered with an error: equal
			// tool errors must not pass as "the same answers".
			if result.IsError != (number == "K-9999") {
				t.Fatalf("%s for %s: an unexpected answer: %s", name, number, resultText(t, result))
			}
			answers[name+" for "+number] = resultText(t, result)
		}
	}
	return answers
}

// Criterion 5 of Spec C2.
func TestAfterAnyToolCallsEveryReadToolReturnsTheSameAnswers(t *testing.T) {
	session := connect(t, startCRM(t))
	before := readToolAnswers(t, session)

	// Calls of every Tool, right and wrong, with an address of a seed customer
	// among them: a report for a customer's address must not touch the customer.
	seedAddress := seedCustomers(t)[0]["address"].(map[string]any)
	for round := 0; round < 5; round++ {
		reportOutage(t, session, anOutageAddress)
		reportOutage(t, session, map[string]any{
			"street": seedAddress["street"], "house_number": seedAddress["house_number"], "postcode": seedAddress["postcode"],
		})
		reportOutage(t, session, map[string]any{"postcode": "10999"})
		readToolAnswers(t, session)
	}

	if after := readToolAnswers(t, session); !reflect.DeepEqual(before, after) {
		t.Errorf("the answers of the read Tools changed:\nbefore: %v\nafter:  %v", before, after)
	}
}

// Criterion 6 of Spec C2. No Tool reads the outage log back, so its being
// empty shows only in what an agent gets: a reference number is the entry's
// place in the log, so after a restart the first report gets the first
// reference number again. The server's output proves nothing here, because
// each start of the test writes to an output of its own.
func TestAfterARestartTheOutageLogIsEmptyAndEveryReadToolReturnsTheSameAnswers(t *testing.T) {
	type seen struct {
		readAnswers     map[string]string
		firstReference  any
		secondReference any
	}
	// run starts the mock CRM, reads, reports twice and stops it again.
	run := func() seen {
		address, stop := startStoppableCRM(t)
		defer stop()
		session := connect(t, address)
		defer session.Close()

		var got seen
		got.readAnswers = readToolAnswers(t, session)
		got.firstReference = answerObject(t, reportOutage(t, session, anOutageAddress))["reference_number"]
		got.secondReference = answerObject(t, reportOutage(t, session, anOutageAddress))["reference_number"]
		return got
	}

	before := run()
	after := run()

	if !reflect.DeepEqual(before.readAnswers, after.readAnswers) {
		t.Errorf("the answers of the read Tools changed over a restart:\nbefore: %v\nafter:  %v", before.readAnswers, after.readAnswers)
	}
	if before.firstReference == before.secondReference {
		t.Fatalf("two reports got the same reference number %v, so the test cannot tell an empty outage log from a full one", before.firstReference)
	}
	if after.firstReference != before.firstReference {
		t.Errorf("after a restart the first report got %v, want %v as before it: the outage log was not empty", after.firstReference, before.firstReference)
	}
}

// The MCP client sends arguments that are no JSON object as they are.
func TestReportOutageNamesTheStreetWhenTheArgumentsAreNoObject(t *testing.T) {
	session := connect(t, startCRM(t))
	result, err := session.CallTool(context.Background(), &mcp.CallToolParams{
		Name: "report_outage", Arguments: []string{"Beispielstraße", "10999"},
	})
	if err != nil {
		t.Fatalf("the call failed as an MCP call, not as a Tool: %v", err)
	}

	if got := resultText(t, result); !result.IsError || !strings.Contains(got, "street") || strings.Contains(got, "customer_number") {
		t.Errorf("the answer is no tool error that names the argument street: %q", got)
	}
}
