# 06: Subject warnings, and the check-only start

**Spec:** C4 — Knowledge search (`docs/specs/C4-knowledge-search.md`) · **Implementation Decisions:** 2 (the company notice, the Subject warning, `--check`) · **Acceptance criteria:** 4, 16

**What to build:** A Knowledge editor notices a misspelt Subject, and CI can read every document in without a key. The runtime warns when a Subject is used by only one document, and skips a document of another company with one notice. Started with `--check`, it checks the Agent definition, reads every document in as far as the header, the Passages and the Subject rules, prints the same errors, warnings and notices, and stops.

**Blocked by:** 05 (Recency is enforced in code, by Subject).

**Status:** ready-for-agent

- [ ] A Subject used by only one document, counting all languages, gives a warning, and the runtime starts (criterion 4). A Subject with one German and one English document gives no warning.
- [ ] A file whose `company` differs from the one in the Agent definition is skipped, with one notice.
- [ ] Started check-only on a folder with one wrong document, the runtime names the file and the field and exits non-zero (criterion 16).
- [ ] Started check-only, it makes no embedding call, contacts no MCP server and needs no key (criterion 16).
- [ ] Started check-only on correct documents, it prints the warnings and notices of a normal start and exits with code 0.
- [ ] Two documents that tie on Subject, language, company and valid-from date are also reported by the check-only start.
- [ ] The tests start the runtime on a folder of documents and read the exit code and the messages.
