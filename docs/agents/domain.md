# Domain docs

How the engineering skills (packaged instructions for AI coding agents) should use this repo's domain documentation when exploring the codebase. The repo has a single context: one glossary and one folder of ADRs (architecture decision records) for the whole repo.

## Before exploring, read these

- **`CONTEXT.md`** at the repo root: the glossary. (The skills call this file `GLOSSARY.md`; in this repo it is `CONTEXT.md`.)
- **`docs/adr/`**: read the ADRs that touch the area you are about to work in. They bind all work.
- **`docs/vision.md`**: the quality goals, the MVPs (minimum viable products, the planned releases) and the open questions.

## File structure

```
/
├── CONTEXT.md          ← glossary
├── docs/
│   ├── adr/            ← 0001-one-language-per-component.md, …
│   ├── vision.md
│   └── templates/
├── runtime/  harness/  kiezstrom/  sample-agent/  schemas/
```

## Use the glossary's vocabulary

When your output names a domain concept (in an issue title, a refactor proposal, a hypothesis, a test name), use the term exactly as `CONTEXT.md` defines it, and never the words it lists under _Avoid_.

If the concept you need is not in the glossary yet, there are two possibilities. Either you are inventing language the project does not use, and should reconsider, or there is a real gap. A new concept gets a glossary entry before it gets a name; use the `domain-modeling` skill to add it.

## Flag ADR conflicts

If your output contradicts an existing ADR, say so openly instead of silently ignoring it. Changing course needs a new ADR that replaces (supersedes) the old one:

> _Contradicts ADR-0007 (embedded storage), but worth reopening because…_
