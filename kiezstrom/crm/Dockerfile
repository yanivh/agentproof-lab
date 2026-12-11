# The Kiezstrom mock CRM's container. Build it from this folder: docker build -t agentproof-kiezstrom-crm kiezstrom/crm/
#
# It holds one file, the program, with the seed data built into it (Spec C2, decision 1).
# So a change to the seed data needs a new build.

FROM golang:1.27 AS build
WORKDIR /crm
COPY go.mod go.sum ./
RUN go mod download
COPY *.go ./
COPY seed ./seed
# Without cgo the program needs no library of the system, so it runs in an empty image.
RUN CGO_ENABLED=0 go build -trimpath -ldflags="-s -w" -o /crm/crm .

# An empty image: no shell and no other program. That is why the health check is the
# program itself, started with --check.
FROM scratch
COPY --from=build /crm/crm /crm

# Not root. The program reads and writes no file, so the user needs no name and no folder.
USER 65534:65534
EXPOSE 8080
# Inside a container the mock CRM must listen on every address. Whoever publishes the port
# decides who can reach it: the mock CRM has no login.
ENTRYPOINT ["/crm", "--host", "0.0.0.0"]
