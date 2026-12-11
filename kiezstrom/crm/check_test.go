package main

// The health check of the Compose service (Spec C2, decision 9) is the program
// itself, started with --check: it asks a running mock CRM for its Tools over
// MCP, as an agent would.

import (
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"

	"github.com/modelcontextprotocol/go-sdk/mcp"
)

func TestCheckPassesOnARunningMockCRM(t *testing.T) {
	mcpAddress := startCRM(t)
	if err := checkCRM(mcpAddress); err != nil {
		t.Errorf("the check failed on a running mock CRM: %v", err)
	}
}

func TestCheckFailsWhenNothingAnswers(t *testing.T) {
	mcpAddress, stop := startStoppableCRM(t)
	stop()
	err := checkCRM(mcpAddress)
	if err == nil {
		t.Fatal("the check passed although the mock CRM was stopped")
	}
	if !strings.Contains(err.Error(), mcpAddress) {
		t.Errorf("the message does not name the address %s: %v", mcpAddress, err)
	}
}

// A port that answers is not enough: another program may hold it.
func TestCheckFailsOnAServerThatIsNotTheMockCRM(t *testing.T) {
	other := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) {
		w.Write([]byte("<html>Another program</html>"))
	}))
	t.Cleanup(other.Close)
	if err := checkCRM(other.URL + mcpPath); err == nil {
		t.Error("the check passed on a server that does not speak MCP")
	}
}

// An MCP server that answers is not enough either: an agent can do nothing
// with a mock CRM that offers no Tools.
func TestCheckFailsOnAnMCPServerWithoutTools(t *testing.T) {
	withoutTools := mcp.NewServer(&mcp.Implementation{Name: "stand-in-without-tools", Version: "1"},
		&mcp.ServerOptions{Capabilities: &mcp.ServerCapabilities{Tools: &mcp.ToolCapabilities{}}})
	standIn := httptest.NewServer(mcp.NewStreamableHTTPHandler(
		func(*http.Request) *mcp.Server { return withoutTools },
		&mcp.StreamableHTTPOptions{Stateless: true, JSONResponse: true},
	))
	t.Cleanup(standIn.Close)
	err := checkCRM(standIn.URL)
	if err == nil {
		t.Fatal("the check passed on an MCP server that offers no Tools")
	}
	if !strings.Contains(err.Error(), "offers no Tools") {
		t.Errorf("the message does not say that the server offers no Tools: %v", err)
	}
}
