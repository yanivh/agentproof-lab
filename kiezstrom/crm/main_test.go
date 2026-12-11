package main

import (
	"strings"
	"testing"
)

// The mock CRM has no login, so it must not answer the network unless the
// person who starts it asks for that.
func TestWithoutOptionsTheMockCRMListensOnThisComputerOnly(t *testing.T) {
	address, err := listenAddress(nil)
	if err != nil {
		t.Fatalf("no options were refused: %v", err)
	}
	if address != "127.0.0.1:8080" {
		t.Errorf("the mock CRM listens on %s, want 127.0.0.1:8080", address)
	}
}

// Spec C2, decision 1 fixes port 8080: --host changes the address only.
func TestHostOptionChangesTheAddressAndKeepsThePort(t *testing.T) {
	hosts := map[string]string{
		"0.0.0.0": "0.0.0.0:8080",
		"::1":     "[::1]:8080",
	}
	for host, want := range hosts {
		address, err := listenAddress([]string{"--host", host})
		if err != nil {
			t.Errorf("--host %s was refused: %v", host, err)
			continue
		}
		if address != want {
			t.Errorf("--host %s: the mock CRM listens on %s, want %s", host, address, want)
		}
	}
}

func TestAWrongOptionIsRefusedWithTheOptionThatExists(t *testing.T) {
	wrongOptions := map[string][]string{
		"an unknown option":         {"--port", "9000"},
		"--host without an address": {"--host"},
		"--host with an empty one":  {"--host", ""},
		"a word that is no option":  {"0.0.0.0"},
	}
	for name, options := range wrongOptions {
		address, err := listenAddress(options)
		if err == nil {
			t.Errorf("%s: not refused, the mock CRM would listen on %s", name, address)
			continue
		}
		if !strings.Contains(err.Error(), "--host") {
			t.Errorf("%s: the message does not name the option --host: %v", name, err)
		}
	}
}
