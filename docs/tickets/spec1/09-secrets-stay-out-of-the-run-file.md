# 09: Headers reach the agent and secrets stay out of the Run file

**Spec:** C1 — Walking skeleton (`docs/specs/C1-walking-skeleton.md`) · **Implementation Decisions:** 2 (Base address), 5 (the last bullet), 6 (headers), 12; roadmap decision D5 · **Acceptance criteria:** 13, 18

**What to build:** An Agent engineer in another team can evaluate a closed agent and still share the Run file. The Harness configuration names headers to send to the agent, each with the environment variable that holds its value. The harness sends them on every turn and never writes a header value or an API key to a Run file. A Base address that carries a secret is refused.

**Blocked by:** 07 (`agentproof run` sends fixed caller lines and writes a Run file).

**Status:** ready-for-agent

- [ ] A header named in the Harness configuration is sent to the agent on every turn, with its value read from the environment variable it names.
- [ ] The header's value appears nowhere in the Run file (criterion 13). No API key is written to a Run file either.
- [ ] A Base address that holds a user name, a password or a query part is refused, with a message that points to the headers of the Harness configuration.
- [ ] Nothing of a refused Base address is written to a Run file (criterion 18).
- [ ] The tests run the `agentproof` command against the Scripted agent, which records the headers it received, and search the Run file for the secret.
