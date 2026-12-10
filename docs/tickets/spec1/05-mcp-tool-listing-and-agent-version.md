# 05: MCP Tool listing and the Agent version

**Spec:** C1 — Walking skeleton (`docs/specs/C1-walking-skeleton.md`) · **Implementation Decisions:** 7 (the MCP part), 8 (without the `details` bullet), 14 (stand-in MCP server) · **Acceptance criteria:** 2, 3, 5

**What to build:** At start the runtime asks every MCP server in the Agent definition, over HTTP, for the Tools it offers. It then computes the Agent version once: `<name>@<12 characters of a hash>` over everything that makes up the agent. Every `/turn` answer carries it, so two Runs with the same Agent version ran the same agent. The Tools are listed only; they are not offered to the LLM until C3. The runtime's tests use a stand-in MCP server with a fixed list of Tools, so this Ticket does not need C2.

**Blocked by:** 03 (The runtime loads one Agent definition and answers a turn).

**Status:** ready-for-agent

- [ ] At start the runtime asks every MCP server in the Agent definition for its Tools, and keeps trying for up to 30 seconds.
- [ ] An Agent definition that names an unreachable MCP server stops the runtime with a message that names the server (criterion 5).
- [ ] A header's value for an MCP server is read from the environment variable the Agent definition names.
- [ ] The Tools are not offered to the LLM. MCP servers over stdio are not supported.
- [ ] The Agent version has the form `<name>@<12 characters of a hash>`, and every `/turn` answer carries it in `agent_version`.
- [ ] After a restart, the Agent version differs when one line of the Agent definition changed, when a document in the documents folder changed, when the model changed, and when an MCP server offers a different Tool (criterion 2).
- [ ] The hash also covers the runtime version, which stands for the Fixed prompt text, and the names, descriptions and argument schemas of the Tools.
- [ ] With nothing changed, two starts give the same Agent version (criterion 3).
- [ ] The Agent version is computed once, at start. A change takes effect at the next start.
- [ ] The tests start the runtime on an Agent definition in a throwaway folder, with the Fake LLM and the stand-in MCP server. The hash may get unit tests of its own.
