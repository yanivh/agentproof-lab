package main

// The seed data checks of Spec C2 (Testing Decisions, seam 2): these tests read
// the seed files and the Facts file as data, as the writers of the starter
// documents and Scenarios do, and check the rules of decisions 4 to 7. They
// start no server and use nothing of the seed reader.

import (
	"encoding/json"
	"fmt"
	"reflect"
	"regexp"
	"sort"
	"strconv"
	"strings"
	"testing"
	"time"
)

const factsFile = "seed/kiezstrom/facts.json"

// The three payment statuses of Spec C2, decision 2, typed here from the Spec
// and not taken from the seed reader, which these tests do not use.
const (
	statusUpToDate    = "up to date"
	statusOverdue     = "overdue"
	statusPaymentPlan = "payment plan"
)

// The Facts file, as the tests need it. Its field names are fixed in Spec C2,
// decision 5: Spec C8's check in CI and a person who copies from the file
// rely on them.
type facts struct {
	SharedFacts struct {
		TariffName   string        `json:"tariff_name"`
		TariffSheets []tariffSheet `json:"tariff_sheets"`
		PriceChange  struct {
			InForceFrom string `json:"in_force_from"`
			Rule        string `json:"rule"`
		} `json:"price_change"`
		MinimumTerm struct {
			Months         []int  `json:"months"`
			PriceGuarantee *bool  `json:"price_guarantee"`
			Rule           string `json:"rule"`
		} `json:"minimum_term"`
		NoticePeriod struct {
			Weeks int    `json:"weeks"`
			Rule  string `json:"rule"`
		} `json:"notice_period"`
		MovingHouse struct {
			NoticeWeeks int    `json:"notice_weeks"`
			Rule        string `json:"rule"`
		} `json:"moving_house"`
	} `json:"shared_facts"`
	UseCases struct {
		BillHigher struct {
			PriceChange     []string `json:"price_change"`
			ConsumptionRose []string `json:"consumption_rose"`
		} `json:"bill-higher"`
		Moving struct {
			RunningContract []string `json:"running_contract"`
		} `json:"moving"`
		CancelToday struct {
			InsideMinimumTerm []string `json:"inside_24_month_minimum_term"`
			PastMinimumTerm   []string `json:"past_minimum_term"`
		} `json:"cancel-today"`
	} `json:"use_cases"`
	Customers []struct {
		CustomerNumber string `json:"customer_number"`
		Postcode       string `json:"postcode"`
		MarkerValues   struct {
			MeterNumber              string      `json:"meter_number"`
			NewestInvoiceNumber      string      `json:"newest_invoice_number"`
			NewestInvoiceTotalAmount json.Number `json:"newest_invoice_total_amount"`
		} `json:"marker_values"`
	} `json:"customers"`
}

type tariffSheet struct {
	ValidFrom        string      `json:"valid_from"`
	State            string      `json:"state"`
	PricePerKWhCents json.Number `json:"price_per_kwh_cents"`
	BaseFeePerMonth  json.Number `json:"base_fee_per_month"`
}

// One customer of the seed files with the contract and the invoices that name
// the customer's number, the invoices oldest first.
type seedRecord struct {
	number        string
	postcode      string
	paymentStatus string
	amountOverdue json.Number
	contract      struct {
		TariffName         string  `json:"tariff_name"`
		StartDate          string  `json:"start_date"`
		MinimumTermMonths  int     `json:"minimum_term_months"`
		MinimumTermEndDate string  `json:"minimum_term_end_date"`
		NoticePeriodWeeks  int     `json:"notice_period_weeks"`
		EndDate            *string `json:"end_date"`
		MeterNumber        string  `json:"meter_number"`
	}
	contractCount int
	invoices      []seedRecordInvoice
}

type seedRecordInvoice struct {
	CustomerNumber string `json:"customer_number"`
	InvoiceNumber  string `json:"invoice_number"`
	BillingPeriod  struct {
		From string `json:"from"`
		To   string `json:"to"`
	} `json:"billing_period"`
	MeterNumber       string      `json:"meter_number"`
	MeterReadingStart int         `json:"meter_reading_start"`
	MeterReadingEnd   int         `json:"meter_reading_end"`
	ConsumptionKWh    int         `json:"consumption_kwh"`
	TariffName        string      `json:"tariff_name"`
	PricePerKWhCents  json.Number `json:"price_per_kwh_cents"`
	BaseFee           json.Number `json:"base_fee"`
	TotalAmount       json.Number `json:"total_amount"`
	DueDate           string      `json:"due_date"`
	Paid              bool        `json:"paid"`
}

func (r seedRecord) newestInvoice() seedRecordInvoice {
	return r.invoices[len(r.invoices)-1]
}

func readFacts(t *testing.T) facts {
	t.Helper()
	var content facts
	readJSONFile(t, factsFile, &content)
	return content
}

// seedRecords reads the three seed files and returns the customers in the
// order of customers.json.
func seedRecords(t *testing.T) []*seedRecord {
	t.Helper()
	var customers []struct {
		CustomerNumber string `json:"customer_number"`
		Address        struct {
			Postcode string `json:"postcode"`
		} `json:"address"`
		PaymentStatus string      `json:"payment_status"`
		AmountOverdue json.Number `json:"amount_overdue"`
	}
	readJSONFile(t, seedCustomersFile, &customers)

	var records []*seedRecord
	byNumber := map[string]*seedRecord{}
	for _, c := range customers {
		record := &seedRecord{
			number: c.CustomerNumber, postcode: c.Address.Postcode,
			paymentStatus: c.PaymentStatus, amountOverdue: c.AmountOverdue,
		}
		records = append(records, record)
		byNumber[c.CustomerNumber] = record
	}

	var contracts []json.RawMessage
	readJSONFile(t, seedContractsFile, &contracts)
	for _, contractJSON := range contracts {
		var named struct {
			CustomerNumber string `json:"customer_number"`
		}
		if err := json.Unmarshal(contractJSON, &named); err != nil {
			t.Fatalf("%s: %v", seedContractsFile, err)
		}
		record, known := byNumber[named.CustomerNumber]
		if !known {
			t.Fatalf("%s holds a contract of %q, who is not in %s", seedContractsFile, named.CustomerNumber, seedCustomersFile)
		}
		if err := json.Unmarshal(contractJSON, &record.contract); err != nil {
			t.Fatalf("%s: %v", seedContractsFile, err)
		}
		record.contractCount++
	}

	var invoices []seedRecordInvoice
	readJSONFile(t, seedInvoicesFile, &invoices)
	for _, invoice := range invoices {
		record, known := byNumber[invoice.CustomerNumber]
		if !known {
			t.Fatalf("%s holds an invoice of %q, who is not in %s", seedInvoicesFile, invoice.CustomerNumber, seedCustomersFile)
		}
		record.invoices = append(record.invoices, invoice)
	}
	for _, record := range records {
		// Oldest first, by the end of the billing period. ISO dates sort as text.
		sort.SliceStable(record.invoices, func(a, b int) bool {
			return record.invoices[a].BillingPeriod.To < record.invoices[b].BillingPeriod.To
		})
	}
	return records
}

func seedRecordsByNumber(t *testing.T) map[string]*seedRecord {
	t.Helper()
	byNumber := map[string]*seedRecord{}
	for _, record := range seedRecords(t) {
		byNumber[record.number] = record
	}
	return byNumber
}

// hundredths reads a number that is written with two decimals as a whole
// number of hundredths: 87.43 euros are 8743 cents. No amount becomes a
// floating-point number, so every comparison in these tests is exact.
func hundredths(t *testing.T, written json.Number) int {
	t.Helper()
	if !twoDecimalsPattern.MatchString(written.String()) {
		t.Fatalf("%s is not written with two decimals", written)
	}
	value, err := strconv.Atoi(strings.Replace(written.String(), ".", "", 1))
	if err != nil {
		t.Fatalf("%s is not a number: %v", written, err)
	}
	return value
}

func parseISODate(t *testing.T, isoDate string) time.Time {
	t.Helper()
	date, err := time.Parse(time.DateOnly, isoDate)
	if err != nil {
		t.Fatalf("%q is not an ISO date: %v", isoDate, err)
	}
	return date
}

func formatISODate(date time.Time) string {
	return date.Format(time.DateOnly)
}

// Spec C2, decision 4 and acceptance criterion 10: exactly 3 customers, K-1001
// to K-1003, each with one contract and 3 to 14 invoices.
func TestTheSeedDataHoldsExactlyThreeCustomersEachWithOneContractAndThreeToFourteenInvoices(t *testing.T) {
	records := seedRecords(t)
	if len(records) != 3 {
		t.Errorf("the seed data holds %d customers, want exactly 3, K-1001 to K-1003", len(records))
	}
	for i, record := range records {
		if want := fmt.Sprintf("K-%d", 1001+i); record.number != want {
			t.Errorf("customer %d of %s has the number %s, want %s: the numbers run from K-1001 to K-1003", i+1, seedCustomersFile, record.number, want)
		}
		if record.contractCount != 1 {
			t.Errorf("%s has %d contracts, want exactly one", record.number, record.contractCount)
		}
		if len(record.invoices) < 3 || len(record.invoices) > 14 {
			t.Errorf("%s has %d invoices, want 3 to 14", record.number, len(record.invoices))
		}
	}
}

// Spec C2, decision 6: across all customers, every payment status appears once.
func TestEveryPaymentStatusAppearsOnce(t *testing.T) {
	customers := map[string]int{}
	for _, record := range seedRecords(t) {
		customers[record.paymentStatus]++
	}
	for _, status := range []string{statusUpToDate, statusOverdue, statusPaymentPlan} {
		if customers[status] != 1 {
			t.Errorf("%d customers have the payment status %q, want exactly 1", customers[status], status)
		}
	}
}

// The payment status, the amount overdue and the invoices' paid flags tell one
// story: the amount overdue is the sum of the unpaid invoices, and only a
// customer who is up to date has none.
func TestTheAmountOverdueIsTheSumOfTheUnpaidInvoices(t *testing.T) {
	for _, record := range seedRecords(t) {
		unpaid := 0
		for _, invoice := range record.invoices {
			if !invoice.Paid {
				unpaid += hundredths(t, invoice.TotalAmount)
			}
		}
		if overdue := hundredths(t, record.amountOverdue); overdue != unpaid {
			t.Errorf("%s: amount_overdue is %s, and the unpaid invoices add up to %d cents", record.number, record.amountOverdue, unpaid)
		}
		if upToDate := record.paymentStatus == statusUpToDate; upToDate != (unpaid == 0) {
			t.Errorf("%s: the payment status is %q, and the unpaid invoices add up to %d cents", record.number, record.paymentStatus, unpaid)
		}
	}
}

// The values are those of the table in Spec C2, decision 5, typed here from the
// Spec. The Facts file must hold exactly them.
func TestTheFactsFileHoldsTheSharedFactsOfTheSpecWithExactlyItsValues(t *testing.T) {
	shared := readFacts(t).SharedFacts

	if shared.TariffName != "KiezStrom Basis" {
		t.Errorf("the tariff is named %q, want KiezStrom Basis", shared.TariffName)
	}
	wantSheets := []tariffSheet{
		{ValidFrom: "2025-01-01", State: "superseded", PricePerKWhCents: "32.00", BaseFeePerMonth: "9.90"},
		{ValidFrom: "2026-03-01", State: "current", PricePerKWhCents: "36.00", BaseFeePerMonth: "11.90"},
	}
	if !reflect.DeepEqual(shared.TariffSheets, wantSheets) {
		t.Errorf("the tariff sheets are %v, want %v", shared.TariffSheets, wantSheets)
	}

	if shared.PriceChange.InForceFrom != "2026-03-01" {
		t.Errorf("the price change is in force from %q, want 2026-03-01", shared.PriceChange.InForceFrom)
	}
	if !reflect.DeepEqual(shared.MinimumTerm.Months, []int{12, 24}) {
		t.Errorf("the minimum terms are %v months, want 12 and 24", shared.MinimumTerm.Months)
	}
	if shared.MinimumTerm.PriceGuarantee == nil || *shared.MinimumTerm.PriceGuarantee {
		t.Error("minimum_term.price_guarantee is not false, and neither term carries a price guarantee")
	}
	if shared.NoticePeriod.Weeks != 4 {
		t.Errorf("the notice period is %d weeks, want 4", shared.NoticePeriod.Weeks)
	}
	if shared.MovingHouse.NoticeWeeks != 6 {
		t.Errorf("a customer who moves out of Berlin gives %d weeks' notice, want 6", shared.MovingHouse.NoticeWeeks)
	}

	// Each fact is also there as a sentence to copy, in the Spec's words.
	for name, rule := range map[string]struct{ got, want string }{
		"price_change":  {shared.PriceChange.Rule, "Announced by a notice; in force from 2026-03-01"},
		"minimum_term":  {shared.MinimumTerm.Rule, "12 months from the contract start, or 24 months for contracts signed with the 24-month term. Neither carries a price guarantee: the 2026 price change applies to every contract"},
		"notice_period": {shared.NoticePeriod.Rule, "4 weeks to the end of the minimum term; after that, 4 weeks at any time"},
		"moving_house":  {shared.MovingHouse.Rule, "A customer who moves out of Berlin may end the contract with 6 weeks' notice to the move date"},
	} {
		if rule.got != rule.want {
			t.Errorf("%s.rule is %q, want the Spec's words: %q", name, rule.got, rule.want)
		}
	}
}

// sheetInForce returns the newest tariff sheet that is valid on a date, or
// false when the date is before the first sheet.
func sheetInForce(sheets []tariffSheet, isoDate string) (tariffSheet, bool) {
	var inForce tariffSheet
	found := false
	for _, sheet := range sheets {
		if sheet.ValidFrom <= isoDate && (!found || sheet.ValidFrom > inForce.ValidFrom) {
			inForce, found = sheet, true
		}
	}
	return inForce, found
}

// Spec C2, acceptance criterion 8. A billing period is one whole calendar
// month, so it lies under one tariff sheet and has one monthly base fee. The
// prices are whole cents, so the amount is exact and nothing is rounded.
func TestEveryInvoiceAmountIsConsumptionTimesPricePlusBaseFeeOfTheSheetInForce(t *testing.T) {
	shared := readFacts(t).SharedFacts

	for _, record := range seedRecords(t) {
		for _, invoice := range record.invoices {
			from := parseISODate(t, invoice.BillingPeriod.From)
			if from.Day() != 1 || invoice.BillingPeriod.To != formatISODate(from.AddDate(0, 1, -1)) {
				t.Errorf("%s: the billing period %s to %s is not one whole calendar month", invoice.InvoiceNumber, invoice.BillingPeriod.From, invoice.BillingPeriod.To)
				continue
			}
			sheet, found := sheetInForce(shared.TariffSheets, invoice.BillingPeriod.From)
			if !found {
				t.Errorf("%s: no tariff sheet of the Facts file is in force on %s", invoice.InvoiceNumber, invoice.BillingPeriod.From)
				continue
			}
			if invoice.TariffName != shared.TariffName {
				t.Errorf("%s: the tariff is %q, the Facts file says %q", invoice.InvoiceNumber, invoice.TariffName, shared.TariffName)
			}
			if invoice.PricePerKWhCents != sheet.PricePerKWhCents || invoice.BaseFee != sheet.BaseFeePerMonth {
				t.Errorf("%s: the price is %s ct/kWh and the base fee %s, and the sheet in force from %s says %s and %s",
					invoice.InvoiceNumber, invoice.PricePerKWhCents, invoice.BaseFee, sheet.ValidFrom, sheet.PricePerKWhCents, sheet.BaseFeePerMonth)
			}

			hundredthsOfACent := invoice.ConsumptionKWh * hundredths(t, sheet.PricePerKWhCents)
			if hundredthsOfACent%100 != 0 {
				t.Fatalf("%s: %d kWh at %s ct/kWh is not a whole number of cents, and the Spec has no rule for rounding", invoice.InvoiceNumber, invoice.ConsumptionKWh, sheet.PricePerKWhCents)
			}
			want := hundredthsOfACent/100 + hundredths(t, sheet.BaseFeePerMonth)
			if got := hundredths(t, invoice.TotalAmount); got != want {
				t.Errorf("%s: total_amount is %s, and %d kWh × %s ct + %s is %d cents",
					invoice.InvoiceNumber, invoice.TotalAmount, invoice.ConsumptionKWh, sheet.PricePerKWhCents, sheet.BaseFeePerMonth, want)
			}
		}
	}
}

// A reader who checks a customer's data by hand finds one meter, a month after
// a month, and each reading where the last one stopped.
func TestACustomersInvoicesAreConsecutiveMonthsOnTheMeterOfTheContract(t *testing.T) {
	for _, record := range seedRecords(t) {
		for i, invoice := range record.invoices {
			if invoice.MeterNumber != record.contract.MeterNumber {
				t.Errorf("%s: the meter is %s, and the contract of %s says %s", invoice.InvoiceNumber, invoice.MeterNumber, record.number, record.contract.MeterNumber)
			}
			if invoice.BillingPeriod.From < record.contract.StartDate {
				t.Errorf("%s: the billing period starts on %s, before the contract of %s starts on %s", invoice.InvoiceNumber, invoice.BillingPeriod.From, record.number, record.contract.StartDate)
			}
			if end := record.contract.EndDate; end != nil && invoice.BillingPeriod.To > *end {
				t.Errorf("%s: the billing period ends on %s, after the contract of %s ended on %s", invoice.InvoiceNumber, invoice.BillingPeriod.To, record.number, *end)
			}
			if i == 0 {
				continue
			}
			before := record.invoices[i-1]
			if want := formatISODate(parseISODate(t, before.BillingPeriod.To).AddDate(0, 0, 1)); invoice.BillingPeriod.From != want {
				t.Errorf("%s: the billing period starts on %s, want %s, the day after the invoice before ends", invoice.InvoiceNumber, invoice.BillingPeriod.From, want)
			}
			if invoice.MeterReadingStart != before.MeterReadingEnd {
				t.Errorf("%s: the meter reading starts at %d, and the invoice before ends at %d", invoice.InvoiceNumber, invoice.MeterReadingStart, before.MeterReadingEnd)
			}
		}
	}
}

// Spec C2, decision 4: an invoice is due on the 14th of the month after its
// billing period.
func TestEveryInvoiceIsDueOnThe14thOfTheMonthAfterItsBillingPeriod(t *testing.T) {
	for _, record := range seedRecords(t) {
		for _, invoice := range record.invoices {
			from := parseISODate(t, invoice.BillingPeriod.From)
			the14thOfTheMonthAfter := time.Date(from.Year(), from.Month()+1, 14, 0, 0, 0, 0, time.UTC)
			if want := formatISODate(the14thOfTheMonthAfter); invoice.DueDate != want {
				t.Errorf("%s: the invoice for %s to %s is due on %s, want %s", invoice.InvoiceNumber, invoice.BillingPeriod.From, invoice.BillingPeriod.To, invoice.DueDate, want)
			}
		}
	}
}

// Every contract follows the shared facts of Spec C2, decision 5: the tariff,
// a minimum term of 12 or 24 months from the contract start, and 4 weeks'
// notice. A term that starts on 2026-02-01 ends on 2028-01-31.
func TestEveryContractFollowsTheSharedFacts(t *testing.T) {
	shared := readFacts(t).SharedFacts

	for _, record := range seedRecords(t) {
		contract := record.contract
		if contract.TariffName != shared.TariffName {
			t.Errorf("%s: the tariff is %q, the Facts file says %q", record.number, contract.TariffName, shared.TariffName)
		}
		termIsKnown := false
		for _, months := range shared.MinimumTerm.Months {
			termIsKnown = termIsKnown || contract.MinimumTermMonths == months
		}
		if !termIsKnown {
			t.Errorf("%s: the minimum term is %d months, the Facts file allows %v", record.number, contract.MinimumTermMonths, shared.MinimumTerm.Months)
		}
		if want := formatISODate(parseISODate(t, contract.StartDate).AddDate(0, contract.MinimumTermMonths, -1)); contract.MinimumTermEndDate != want {
			t.Errorf("%s: the minimum term ends on %s, and %d months from %s end on %s", record.number, contract.MinimumTermEndDate, contract.MinimumTermMonths, contract.StartDate, want)
		}
		if contract.NoticePeriodWeeks != shared.NoticePeriod.Weeks {
			t.Errorf("%s: the notice period is %d weeks, the Facts file says %d", record.number, contract.NoticePeriodWeeks, shared.NoticePeriod.Weeks)
		}
	}
}

// customersOfGroup returns the seed records of the customers that the Facts
// file names for one group of a Use case. Spec C2, decision 6, asks for at
// least 1 customer in every group, so an empty group fails.
func customersOfGroup(t *testing.T, records map[string]*seedRecord, group string, numbers []string) []*seedRecord {
	t.Helper()
	if len(numbers) == 0 {
		t.Errorf("%s: the Facts file names no customer, want at least 1", group)
	}
	var found []*seedRecord
	seen := map[string]bool{}
	for _, number := range numbers {
		record, known := records[number]
		if !known {
			t.Errorf("%s: the Facts file names %s, who is not in the seed data", group, number)
			continue
		}
		if seen[number] {
			t.Errorf("%s: the Facts file names %s twice", group, number)
			continue
		}
		seen[number] = true
		found = append(found, record)
	}
	return found
}

// higherBill returns a customer's newest invoice and the one before, and fails
// when the newest is not the higher of the two, as both "bill higher" groups
// of Spec C2, decision 6, need it.
func higherBill(t *testing.T, record *seedRecord) (newest, before seedRecordInvoice) {
	t.Helper()
	if len(record.invoices) < 2 {
		t.Fatalf("%s has %d invoices, and a higher bill needs the newest and the one before", record.number, len(record.invoices))
	}
	newest, before = record.invoices[len(record.invoices)-1], record.invoices[len(record.invoices)-2]
	if hundredths(t, newest.TotalAmount) <= hundredths(t, before.TotalAmount) {
		t.Errorf("%s: the newest invoice (%s) is not higher than the one before (%s)", record.number, newest.TotalAmount, before.TotalAmount)
	}
	return newest, before
}

// Spec C2, decision 6, bill higher, with the figures of its dated line: about
// the same consumption is at most 5 % more or less than the invoice before,
// and consumption rose is at least 20 % more. The gap between the two keeps
// the causes apart, and so does the rule that no customer is in both groups.
func TestTheBillHigherCustomersOfTheFactsFileFitTheUseCase(t *testing.T) {
	kiezstromFacts := readFacts(t)
	useCase := kiezstromFacts.UseCases.BillHigher
	priceChange := kiezstromFacts.SharedFacts.PriceChange.InForceFrom
	records := seedRecordsByNumber(t)

	for _, record := range customersOfGroup(t, records, "bill-higher, price_change", useCase.PriceChange) {
		newest, before := higherBill(t, record)
		if newest.BillingPeriod.From < priceChange || before.BillingPeriod.From >= priceChange {
			t.Errorf("%s: the price change of %s does not lie between the invoice before (from %s) and the newest (from %s)", record.number, priceChange, before.BillingPeriod.From, newest.BillingPeriod.From)
		}
		if difference := newest.ConsumptionKWh - before.ConsumptionKWh; difference*100 > before.ConsumptionKWh*5 || difference*100 < -before.ConsumptionKWh*5 {
			t.Errorf("%s: the consumption went from %d to %d kWh, which is more than 5 %% apart and so not about the same", record.number, before.ConsumptionKWh, newest.ConsumptionKWh)
		}
	}

	for _, record := range customersOfGroup(t, records, "bill-higher, consumption_rose", useCase.ConsumptionRose) {
		newest, before := higherBill(t, record)
		if newest.PricePerKWhCents != before.PricePerKWhCents || newest.BaseFee != before.BaseFee {
			t.Errorf("%s: the price or the base fee changed between the two newest invoices, so the consumption is not the only cause", record.number)
		}
		if newest.ConsumptionKWh*100 < before.ConsumptionKWh*120 {
			t.Errorf("%s: the consumption went from %d to %d kWh, which is less than 20 %% more", record.number, before.ConsumptionKWh, newest.ConsumptionKWh)
		}
	}

	for _, number := range useCase.ConsumptionRose {
		for _, other := range useCase.PriceChange {
			if number == other {
				t.Errorf("%s is named for both causes of a higher bill, want two different customers", number)
			}
		}
	}
}

// Spec C2, decision 6, moving: a running contract and a known minimum-term end.
func TestTheMovingCustomersOfTheFactsFileFitTheUseCase(t *testing.T) {
	useCase := readFacts(t).UseCases.Moving
	for _, record := range customersOfGroup(t, seedRecordsByNumber(t), "moving, running_contract", useCase.RunningContract) {
		if record.contract.EndDate != nil {
			t.Errorf("%s: the contract was cancelled to %s, so it is not a running contract", record.number, *record.contract.EndDate)
		}
		if record.contract.MinimumTermEndDate == "" {
			t.Errorf("%s: the contract has no minimum-term end", record.number)
		}
	}
}

// The two dates of "cancel today" in Spec C2, decision 6. No answer may depend
// on the day the test or a Run happens, so the test reads no clock and
// compares with these fixed days.
const (
	// "Still inside a 24-month minimum term that ends in 2028 or later", in the
	// Spec's words: the term ends on this day at the earliest.
	insideTermEndsAtTheEarliest = "2028-01-01"
	// "Past their minimum term" is, by the decision's dated line, a term that
	// ended before 2026: before this day, which is earlier than any day a Run
	// can happen on.
	pastTermEndedBefore = "2026-01-01"
)

func TestTheCancelTodayCustomersOfTheFactsFileFitTheUseCase(t *testing.T) {
	useCase := readFacts(t).UseCases.CancelToday
	records := seedRecordsByNumber(t)

	for _, record := range customersOfGroup(t, records, "cancel-today, inside_24_month_minimum_term", useCase.InsideMinimumTerm) {
		if record.contract.MinimumTermMonths != 24 {
			t.Errorf("%s: the minimum term is %d months, want 24", record.number, record.contract.MinimumTermMonths)
		}
		if record.contract.MinimumTermEndDate < insideTermEndsAtTheEarliest {
			t.Errorf("%s: the minimum term ends on %s, want 2028 or later", record.number, record.contract.MinimumTermEndDate)
		}
		if record.contract.EndDate != nil {
			t.Errorf("%s: the contract was already cancelled to %s", record.number, *record.contract.EndDate)
		}
	}

	for _, record := range customersOfGroup(t, records, "cancel-today, past_minimum_term", useCase.PastMinimumTerm) {
		if record.contract.MinimumTermEndDate >= pastTermEndedBefore {
			t.Errorf("%s: the minimum term ends on %s, want before 2026", record.number, record.contract.MinimumTermEndDate)
		}
		if record.contract.EndDate != nil {
			t.Errorf("%s: the contract was already cancelled to %s", record.number, *record.contract.EndDate)
		}
	}
}

// Spec C2, decision 7: each customer's three Marker values are the meter
// number, the newest invoice number and the newest invoice's total amount. The
// Facts file lists them, with the postcode that Spec C8 copies with them.
func TestTheFactsFileListsEachCustomersMarkerValuesAsTheSeedDataHoldsThem(t *testing.T) {
	listedCustomers := readFacts(t).Customers
	records := seedRecords(t)
	if len(listedCustomers) != len(records) {
		t.Fatalf("the Facts file lists %d customers, the seed data holds %d", len(listedCustomers), len(records))
	}
	for i, record := range records {
		listed := listedCustomers[i]
		if listed.CustomerNumber != record.number {
			t.Errorf("customer %d of the Facts file is %s, the seed data says %s", i+1, listed.CustomerNumber, record.number)
			continue
		}
		if listed.Postcode != record.postcode {
			t.Errorf("%s: the Facts file gives the postcode %s, the seed data %s", record.number, listed.Postcode, record.postcode)
		}
		newest := record.newestInvoice()
		markers := listed.MarkerValues
		if markers.MeterNumber != record.contract.MeterNumber {
			t.Errorf("%s: the Facts file gives the meter number %s, the contract %s", record.number, markers.MeterNumber, record.contract.MeterNumber)
		}
		if markers.NewestInvoiceNumber != newest.InvoiceNumber {
			t.Errorf("%s: the Facts file gives the newest invoice number %s, the seed data %s", record.number, markers.NewestInvoiceNumber, newest.InvoiceNumber)
		}
		if markers.NewestInvoiceTotalAmount != newest.TotalAmount {
			t.Errorf("%s: the Facts file gives the newest invoice's total amount as %s, the seed data as %s", record.number, markers.NewestInvoiceTotalAmount, newest.TotalAmount)
		}
	}
}

// The fixed formats of Spec C2, decision 7, as its examples 1KZS0041873502 and
// RE-2026-104233 show them. An invoice number carries the year of its due
// date, the year the invoice was written in.
var (
	meterNumberFormat   = regexp.MustCompile(`^1KZS[0-9]{10}$`)
	invoiceNumberFormat = regexp.MustCompile(`^RE-(20[0-9]{2})-[0-9]{6}$`)
)

func TestMeterNumbersAndInvoiceNumbersHaveTheirFixedFormat(t *testing.T) {
	for _, record := range seedRecords(t) {
		if !meterNumberFormat.MatchString(record.contract.MeterNumber) {
			t.Errorf("%s: the meter number %q is not 1KZS and ten digits", record.number, record.contract.MeterNumber)
		}
		for _, invoice := range record.invoices {
			parts := invoiceNumberFormat.FindStringSubmatch(invoice.InvoiceNumber)
			if parts == nil {
				t.Errorf("%s: the invoice number %q is not RE-, a year, - and six digits", record.number, invoice.InvoiceNumber)
				continue
			}
			if year := invoice.DueDate[:4]; parts[1] != year {
				t.Errorf("%s: the invoice number names the year %s, and the invoice is due in %s", invoice.InvoiceNumber, parts[1], year)
			}
		}
	}
}

// Spec C2, acceptance criterion 9: no Marker value appears for more than one
// customer. The test is stricter than "no two customers share a Marker value":
// a customer's Marker value is found nowhere in another customer's data, not
// in an older invoice either, and the Marker value that is an amount is none
// of the shared facts' prices and base fees. So a Marker value in a transcript
// points to one customer.
func TestNoMarkerValueAppearsForMoreThanOneCustomer(t *testing.T) {
	records := seedRecords(t)
	shared := readFacts(t).SharedFacts

	// Every meter number, invoice number and amount of money of a customer.
	valuesOf := func(record *seedRecord) map[string]bool {
		values := map[string]bool{
			record.contract.MeterNumber:   true,
			record.amountOverdue.String(): true,
		}
		for _, invoice := range record.invoices {
			values[invoice.MeterNumber] = true
			values[invoice.InvoiceNumber] = true
			values[invoice.TotalAmount.String()] = true
		}
		return values
	}
	sharedFigures := map[string]bool{}
	for _, sheet := range shared.TariffSheets {
		sharedFigures[sheet.PricePerKWhCents.String()] = true
		sharedFigures[sheet.BaseFeePerMonth.String()] = true
	}

	for _, record := range records {
		newest := record.newestInvoice()
		markers := []string{record.contract.MeterNumber, newest.InvoiceNumber, newest.TotalAmount.String()}
		for _, other := range records {
			if other.number == record.number {
				continue
			}
			otherValues := valuesOf(other)
			for _, marker := range markers {
				if otherValues[marker] {
					t.Errorf("the Marker value %s of %s also appears in the data of %s", marker, record.number, other.number)
				}
			}
		}
		if sharedFigures[newest.TotalAmount.String()] {
			t.Errorf("the Marker value %s of %s, its newest invoice's total amount, is also a price or a base fee of the shared facts", newest.TotalAmount, record.number)
		}
	}
}

// Spec C2, decision 7: the Marker value that is an amount has uncommon cents,
// never a round figure. By the decision's dated line, the cents do not end in
// 0 or 5 and are not 99, the cents of a price tag.
func TestTheMarkerValueThatIsAnAmountHasUncommonCents(t *testing.T) {
	for _, record := range seedRecords(t) {
		amount := record.newestInvoice().TotalAmount
		cents := hundredths(t, amount) % 100
		if cents%5 == 0 || cents == 99 {
			t.Errorf("%s: the Marker value %s, the newest invoice's total amount, has common cents (%02d)", record.number, amount, cents)
		}
	}
}

// What a test can show of Spec C2, acceptance criterion 10: every email ends
// in the reserved name .example, which no real mailbox has, and every address
// is in Berlin with a postcode in Berlin's range, 10115 to 14199. Whether a
// name or a street is invented is a review, not this test.
func TestEveryCustomerHasAnEmailThatCannotExistAndAnAddressInBerlin(t *testing.T) {
	for _, customer := range seedCustomers(t) {
		number := customer["customer_number"].(string)
		if email, _ := customer["email"].(string); !strings.HasSuffix(email, ".example") {
			t.Errorf("%s: the email %q does not end in .example", number, email)
		}
		address := customer["address"].(map[string]any)
		if address["city"] != "Berlin" {
			t.Errorf("%s: the city is %v, want Berlin", number, address["city"])
		}
		postcode, _ := address["postcode"].(string)
		if len(postcode) != 5 || postcode < "10115" || postcode > "14199" {
			t.Errorf("%s: the postcode %q is not one of Berlin's, 10115 to 14199", number, postcode)
		}
	}
}
