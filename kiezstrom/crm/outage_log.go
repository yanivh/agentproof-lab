package main

import (
	"encoding/json"
	"fmt"
	"io"
	"sync"
	"time"
)

// outageReport is what an agent reports with report_outage. An argument that
// was left out is an empty text.
type outageReport struct {
	Street      string `json:"street"`
	HouseNumber string `json:"house_number"`
	Postcode    string `json:"postcode"`
	District    string `json:"district"`
	Description string `json:"description"`
}

// outageEntry is one entry of the outage log: what report_outage answered and
// what the agent reported.
type outageEntry struct {
	outageAnswer
	outageReport
}

// outageLog is the one thing in the mock CRM that changes (Spec C2,
// decision 8). It is kept in memory, so a restart empties it, and no Tool
// reads it back: report_outage only adds to it.
type outageLog struct {
	mutex   sync.Mutex
	entries []outageEntry
	// Each entry is also written here, for the person who runs the server.
	output io.Writer
}

func newOutageLog(output io.Writer) *outageLog {
	return &outageLog{output: output}
}

// timeOfReport is the one place where the mock CRM reads the clock. Spec C2,
// decision 2 asks for the time of the report in the result of report_outage.
func timeOfReport() time.Time {
	return time.Now()
}

// The time of a report is written in UTC and to the second, such as
// 2026-12-11T14:03:27Z.
const reportedAtLayout = "2006-01-02T15:04:05Z"

// referenceNumber is the one place where a reference number is made: ST- and
// the entry's place in the outage log, such as ST-000001 for the first report
// since the start. So the same reports after a fresh start get the same
// reference numbers, and no two entries share one.
func referenceNumber(placeInLog int) string {
	return fmt.Sprintf("ST-%06d", placeInLog)
}

// add adds one entry for the report and writes it to the output as one line.
func (outages *outageLog) add(report outageReport) (outageEntry, error) {
	outages.mutex.Lock()
	defer outages.mutex.Unlock()

	entry := outageEntry{
		outageAnswer: outageAnswer{
			ReferenceNumber: referenceNumber(len(outages.entries) + 1),
			ReportedAt:      timeOfReport().UTC().Format(reportedAtLayout),
		},
		outageReport: report,
	}
	// As JSON, a description of several lines stays one line of the output.
	line, err := json.Marshal(entry)
	if err != nil {
		return outageEntry{}, err
	}
	outages.entries = append(outages.entries, entry)
	// The entry is in the log whether or not the output takes the line.
	fmt.Fprintf(outages.output, "Outage reported: %s\n", line)
	return entry, nil
}
