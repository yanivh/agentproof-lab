// The Kiezstrom mock CRM: an MCP server that offers the Kiezstrom Tools over
// HTTP (Spec C2). It is a test stand-in with synthetic data only, so it asks
// for no key and no login, and it must never hold real data.
package main

import (
	"errors"
	"flag"
	"fmt"
	"io"
	"log"
	"net"
	"net/http"
	"os"
	"time"
)

// Spec C2, decision 1 fixes the port and the path.
const (
	port    = "8080"
	mcpPath = "/mcp"
)

// The server has no login, so by default only this computer reaches it.
const thisComputerOnly = "127.0.0.1"

const usage = `Usage: crm [--host <address>]

Starts the Kiezstrom mock CRM, an MCP server, at the path ` + mcpPath + ` on port ` + port + `.

  --host <address>    The address to listen on. Default: ` + thisComputerOnly + `, this computer only.
                      The mock CRM has no login: give another address, such as 0.0.0.0
                      in a container, only where the network around it is closed.
`

var errUsageAsked = errors.New("the usage was asked for")

// listenAddress reads the program's options and returns the address and port
// the server listens on.
func listenAddress(options []string) (string, error) {
	flags := flag.NewFlagSet("crm", flag.ContinueOnError)
	flags.SetOutput(io.Discard)
	host := flags.String("host", thisComputerOnly, "")
	if err := flags.Parse(options); err != nil {
		if errors.Is(err, flag.ErrHelp) {
			return "", errUsageAsked
		}
		return "", fmt.Errorf("%w. The only option is --host <address>", err)
	}
	if flags.NArg() > 0 {
		return "", fmt.Errorf("%q is not an option. The only option is --host <address>", flags.Arg(0))
	}
	if *host == "" {
		return "", errors.New("--host needs an address, such as 127.0.0.1")
	}
	return net.JoinHostPort(*host, port), nil
}

func main() {
	log.SetFlags(0)
	address, err := listenAddress(os.Args[1:])
	if errors.Is(err, errUsageAsked) {
		fmt.Print(usage)
		return
	}
	if err != nil {
		fmt.Fprintf(os.Stderr, "The Kiezstrom mock CRM cannot start: %v.\n\n%s", err, usage)
		os.Exit(2)
	}
	// The outage log is written where the server's other messages go.
	handler, err := newHandler(log.Writer())
	if err != nil {
		log.Fatalf("The Kiezstrom mock CRM cannot start: %v.", err)
	}
	listener, err := net.Listen("tcp", address)
	if err != nil {
		log.Fatalf("The Kiezstrom mock CRM cannot start: it cannot listen on %s: %v. "+
			"If another program uses port %s, such as a mock CRM that is still running, stop it and start again. "+
			"If the address given with --host is not one of this computer's, give one that is.", address, err, port)
	}
	log.Printf("The Kiezstrom mock CRM offers its Tools over MCP at http://%s%s", address, mcpPath)
	server := &http.Server{Handler: handler, ReadHeaderTimeout: 10 * time.Second}
	log.Fatalf("The Kiezstrom mock CRM stopped: %v. Start it again.", server.Serve(listener))
}
