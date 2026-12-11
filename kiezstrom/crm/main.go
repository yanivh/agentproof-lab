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

// The MCP address that --check asks at: the mock CRM that runs on this
// computer, which in a container is the container itself.
const checkedMCPAddress = "http://" + thisComputerOnly + ":" + port + mcpPath

const usage = `Usage: crm [--host <address>]
       crm --check

Starts the Kiezstrom mock CRM, an MCP server, at the path ` + mcpPath + ` on port ` + port + `.

  --host <address>    The address to listen on. Default: ` + thisComputerOnly + `, this computer only.
                      The mock CRM has no login: give another address, such as 0.0.0.0
                      in a container, only where the network around it is closed.
  --check             Start nothing. Ask the mock CRM that runs on this computer for its
                      Tools, and end with exit code 0 when it answers and 1 when it does
                      not. It is the health check of the container.
`

const optionsHint = "The options are --host <address> and --check"

var errUsageAsked = errors.New("the usage was asked for")

// options is what the person who started the program asked for.
type options struct {
	// hostAndPort is where a mock CRM listens. A check does not read it: it
	// always asks at checkedMCPAddress.
	hostAndPort string
	// check asks for a check of the mock CRM that is running, not for a start.
	check bool
}

// readOptions reads the program's options.
func readOptions(arguments []string) (options, error) {
	flags := flag.NewFlagSet("crm", flag.ContinueOnError)
	flags.SetOutput(io.Discard)
	host := flags.String("host", thisComputerOnly, "")
	check := flags.Bool("check", false, "")
	if err := flags.Parse(arguments); err != nil {
		if errors.Is(err, flag.ErrHelp) {
			return options{}, errUsageAsked
		}
		return options{}, fmt.Errorf("%w. %s", err, optionsHint)
	}
	if flags.NArg() > 0 {
		return options{}, fmt.Errorf("%q is not an option. %s", flags.Arg(0), optionsHint)
	}
	if *host == "" {
		return options{}, errors.New("--host needs an address, such as 127.0.0.1")
	}
	hostGiven := false
	flags.Visit(func(given *flag.Flag) { hostGiven = hostGiven || given.Name == "host" })
	if *check && hostGiven {
		// In a container --host is 0.0.0.0, an address nothing can be asked at.
		return options{}, errors.New("--check asks the mock CRM on this computer, at " + thisComputerOnly +
			", and takes no --host. Give --check alone")
	}
	return options{hostAndPort: net.JoinHostPort(*host, port), check: *check}, nil
}

func main() {
	log.SetFlags(0)
	asked, err := readOptions(os.Args[1:])
	if errors.Is(err, errUsageAsked) {
		fmt.Print(usage)
		return
	}
	if err != nil {
		fmt.Fprintf(os.Stderr, "The Kiezstrom mock CRM cannot start: %v.\n\n%s", err, usage)
		os.Exit(2)
	}
	if asked.check {
		if err := checkCRM(checkedMCPAddress); err != nil {
			log.Printf("The Kiezstrom mock CRM does not answer: %v. "+
				"If it has just been started, check again in a few seconds. If it is not running, start it.", err)
			os.Exit(1)
		}
		return
	}
	hostAndPort := asked.hostAndPort
	// The outage log is written where the server's other messages go.
	handler, err := newHandler(log.Writer())
	if err != nil {
		log.Fatalf("The Kiezstrom mock CRM cannot start: %v.", err)
	}
	listener, err := net.Listen("tcp", hostAndPort)
	if err != nil {
		log.Fatalf("The Kiezstrom mock CRM cannot start: it cannot listen on %s: %v. "+
			"If another program uses port %s, such as a mock CRM that is still running, stop it and start again. "+
			"If the address given with --host is not one of this computer's, give one that is.", hostAndPort, err, port)
	}
	log.Printf("The Kiezstrom mock CRM offers its Tools over MCP at http://%s%s", hostAndPort, mcpPath)
	server := &http.Server{Handler: handler, ReadHeaderTimeout: 10 * time.Second}
	log.Fatalf("The Kiezstrom mock CRM stopped: %v. Start it again.", server.Serve(listener))
}
