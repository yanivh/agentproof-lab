package main

import (
	"strings"
	"testing"
)

// The mock CRM has no login, so it must not answer the network unless the
// person who starts it asks for that.
func TestWithoutOptionsTheMockCRMListensOnThisComputerOnly(t *testing.T) {
	asked, err := readOptions(nil)
	if err != nil {
		t.Fatalf("no options were refused: %v", err)
	}
	if asked.hostAndPort != "127.0.0.1:8080" {
		t.Errorf("the mock CRM listens on %s, want 127.0.0.1:8080", asked.hostAndPort)
	}
	if asked.check {
		t.Error("without options the program checks a mock CRM, want it to start one")
	}
}

// Spec C2, decision 1 fixes port 8080: --host changes the address only.
func TestHostOptionChangesTheAddressAndKeepsThePort(t *testing.T) {
	hosts := map[string]string{
		"0.0.0.0": "0.0.0.0:8080",
		"::1":     "[::1]:8080",
	}
	for host, want := range hosts {
		asked, err := readOptions([]string{"--host", host})
		if err != nil {
			t.Errorf("--host %s was refused: %v", host, err)
			continue
		}
		if asked.hostAndPort != want {
			t.Errorf("--host %s: the mock CRM listens on %s, want %s", host, asked.hostAndPort, want)
		}
	}
}

func TestAWrongOptionIsRefusedWithTheOptionsThatExist(t *testing.T) {
	wrongOptions := map[string][]string{
		"an unknown option":         {"--port", "9000"},
		"--host without an address": {"--host"},
		"a word that is no option":  {"0.0.0.0"},
	}
	for name, arguments := range wrongOptions {
		asked, err := readOptions(arguments)
		if err == nil {
			t.Errorf("%s: not refused, the mock CRM would listen on %s", name, asked.hostAndPort)
			continue
		}
		for _, option := range []string{"--host", "--check"} {
			if !strings.Contains(err.Error(), option) {
				t.Errorf("%s: the message does not name the option %s: %v", name, option, err)
			}
		}
	}
}

// An empty address would make the mock CRM listen on every address of this
// computer, the network included.
func TestHostOptionWithAnEmptyAddressIsRefusedWithAnExample(t *testing.T) {
	asked, err := readOptions([]string{"--host", ""})
	if err == nil {
		t.Fatalf("--host with an empty address was not refused, the mock CRM would listen on %s", asked.hostAndPort)
	}
	if !strings.Contains(err.Error(), "--host") || !strings.Contains(err.Error(), "127.0.0.1") {
		t.Errorf("the message does not name --host and an address to give: %v", err)
	}
}

// The health check of the Compose service: the program asks the mock CRM that
// runs next to it, in the same container, so it asks this computer.
func TestCheckOptionAsksTheMockCRMOnThisComputer(t *testing.T) {
	asked, err := readOptions([]string{"--check"})
	if err != nil {
		t.Fatalf("--check was refused: %v", err)
	}
	if !asked.check {
		t.Error("--check starts a mock CRM, want it to check one")
	}
	if checkedMCPAddress != "http://127.0.0.1:8080/mcp" {
		t.Errorf("--check asks %s, want http://127.0.0.1:8080/mcp", checkedMCPAddress)
	}
}

// --host says where a mock CRM listens, and in a container that is 0.0.0.0,
// an address nothing can be asked at. So the two options do not go together.
func TestCheckOptionWithHostIsRefused(t *testing.T) {
	asked, err := readOptions([]string{"--check", "--host", "0.0.0.0"})
	if err == nil {
		t.Fatalf("--check with --host was not refused: it would listen on %s", asked.hostAndPort)
	}
	if !strings.Contains(err.Error(), "--check") || !strings.Contains(err.Error(), "--host") {
		t.Errorf("the message does not name both options: %v", err)
	}
}
