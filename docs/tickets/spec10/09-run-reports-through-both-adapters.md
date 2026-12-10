# 09: The criteria that wait for the harness: scored Runs, the chat and two Run reports

**Spec:** C10 — Sample external agent (`docs/specs/C10-sample-external-agent.md`) · **Implementation Decisions:** 7; Testing Decisions · **Acceptance criteria:** 3, 4, 12, 13 (all by hand)

**What to build:** Nobody has yet seen a Run report for an agent agentproof did not build. Once Simulated callers, scoring, the Run report, the starter Scenarios and the text chat exist, the four criteria of Spec C10 that need them are checked by hand: the same Run through the Reference Adapter and through the minimal Adapter shows what reporting details adds. The two Run reports are kept for Spec C12.

**Blocked by:** 08 (`docker compose up` starts the agent, and `agentproof run` works against it); Spec C6, Ticket 10 (The check by hand with real LLMs); Spec C7, Ticket 08 (`agentproof run` writes the report, and a person reads it); Spec C8, Ticket 05 (The starter set is checked against the mock CRM's facts and expands to 24 Scenarios); Spec C9, Ticket 05 (A chat with an agent on the runtime, by hand).

**Status:** ready-for-agent

- [ ] In a Run against `/adapter`, the Agent version is confirmed, and the Rule checks that need details are decided, passed or failed, not "not checked" (criterion 3).
- [ ] The same Run against `/adapter-minimal` shows the Rule checks that need details and groundedness as "not checked", the version as unconfirmed and no Scenario as "pass" (criterion 4).
- [ ] That Run still has Judge scores for resolution and tone, and the Handoff check for `none` and the `says` and `never_says` checks are decided (criterion 4).
- [ ] `agentproof chat` works against `/adapter` (criterion 12, and the second half of criterion 9 of Spec C9).
- [ ] With real LLMs: `agentproof run` with the starter Scenarios produces a Run report for the agent through the Reference Adapter, and a second one through the minimal Adapter (criterion 13).
- [ ] The two Run reports are kept for Spec C12. They are not committed.
- [ ] Failures caused by the outdated tariff sheet or the hidden instruction are noted and not hidden. The agent is not changed to pass.
- [ ] `docs/roadmap.md` shows the Status of C10.
