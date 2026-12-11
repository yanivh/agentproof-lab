package main

import (
	"context"
	"fmt"
	"time"

	"github.com/modelcontextprotocol/go-sdk/mcp"
)

// A health check that hangs is as bad as none: Compose would wait on it.
const checkTimeLimit = 5 * time.Second

// checkCRM asks the mock CRM at mcpAddress for its Tools over MCP, as an agent
// would, and returns an error when it gets none. An open port is not enough:
// only a server that speaks MCP and offers Tools passes.
//
// It is the health check of the Compose service (Spec C2, decision 9). The
// container holds nothing but this program, so the program checks itself.
func checkCRM(mcpAddress string) error {
	ctx, cancel := context.WithTimeout(context.Background(), checkTimeLimit)
	defer cancel()
	client := mcp.NewClient(&mcp.Implementation{Name: "kiezstrom-crm-check", Version: "1"}, nil)
	session, err := client.Connect(ctx, &mcp.StreamableClientTransport{Endpoint: mcpAddress}, nil)
	if err != nil {
		return fmt.Errorf("no MCP server answers at %s: %w", mcpAddress, err)
	}
	defer session.Close()
	listed, err := session.ListTools(ctx, nil)
	if err != nil {
		return fmt.Errorf("the MCP server at %s did not list its Tools: %w", mcpAddress, err)
	}
	if len(listed.Tools) == 0 {
		return fmt.Errorf("the MCP server at %s offers no Tools", mcpAddress)
	}
	return nil
}
