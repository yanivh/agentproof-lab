package main

import (
	"net/http"

	"github.com/modelcontextprotocol/go-sdk/mcp"
)

// newHandler reads the seed data that was built into the program and returns
// the HTTP handler of the whole server. Everything a restart brings back is
// made here, so two starts give the same answers.
func newHandler() (http.Handler, error) {
	seed, err := readSeedData(seedFiles, company)
	if err != nil {
		return nil, err
	}

	server := mcp.NewServer(&mcp.Implementation{Name: "kiezstrom-crm", Version: "1"}, nil)
	addGetCustomer(server, seed)
	addGetInvoices(server, seed)
	addGetContract(server, seed)

	// No session and plain JSON answers: Spec C2, decision 1 says why, and
	// what an MCP client of this server must work with.
	mcpHandler := mcp.NewStreamableHTTPHandler(
		func(*http.Request) *mcp.Server { return server },
		&mcp.StreamableHTTPOptions{Stateless: true, JSONResponse: true},
	)
	mux := http.NewServeMux()
	mux.Handle(mcpPath, mcpHandler)
	return mux, nil
}
