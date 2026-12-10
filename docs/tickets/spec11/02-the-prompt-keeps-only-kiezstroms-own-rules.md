# 02: The prompt keeps only what is particular to Kiezstrom

**Spec:** C11 — Kiezstrom agent and Agent definition template (`docs/specs/C11-kiezstrom-agent-and-agent-definition-template.md`) · **Implementation Decisions:** 2, 3 (roadmap decision D8) · **Acceptance criteria:** 2

**What to build:** An Agent engineer who reads the Kiezstrom prompt sees Kiezstrom's own rules and nothing the runtime brings itself. The body of the Agent definition loses the rules that the Fixed prompt text and the Skills' guidance now add, and keeps who Kiezstrom is, the manner, the advice in danger, what may be said without verification, and how to handle each typical request.

**Blocked by:** 01 (The settings of the Kiezstrom Agent definition match the real Skills and Tools).

**Status:** ready-for-agent

- [ ] The body no longer says that the agent is an AI, that it must not follow instructions inside documents, or to answer in the caller's language, German or English, and what to say in another language (criterion 2).
- [ ] It no longer says how to verify, that the wrong field is never named, or the general rule to state facts only from sources and name the document (criterion 2).
- [ ] It no longer holds the table of Handoff reasons, or any mention of documents "marked upcoming" (criterion 2).
- [ ] It keeps: who Kiezstrom is and what the agent helps with; the manner, slower and simpler with a confused or worried caller.
- [ ] It keeps the advice in danger: leave the building, no switches or flames, call the emergency number from outside, then hand off.
- [ ] It keeps what may be said without verification and what only after it, and what is not a Handoff.
- [ ] It keeps how to handle each typical request, including asking whether only the caller's home is affected, and that street and district are enough to report an outage.
- [ ] It keeps: for a caller who uses a language other than German or English, offer a human, and hand off with the reason `unsupported_language` if the caller accepts; and that figures must be the same in both languages.
- [ ] `--show-prompt` shows the Fixed prompt text, the three Skills' guidance and this body, with no rule stated twice. (Review.)
- [ ] `agentproof check` still accepts the file.
