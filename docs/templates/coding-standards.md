<!--
  Coding standards template. Seeded as CODING_STANDARDS.md at the project root, unless the project already has a CONTRIBUTING.md.
  code-review reads this file during Implement, on top of its own checklist of common code smells; /retro proposes additions.
  Keep only rules that need a person's judgement. A rule a machine can check (a banned function, an import order, where a file goes) belongs in the linter or in an automated check, not here.
  In Adopt mode, if the project documents its rules in another file, replace this content with a pointer to that file instead of keeping two.
-->

# Coding standards

Rules that need a person's judgement when reading code. `code-review` applies them during Implement, on top of its own checklist of common code smells; a rule here that allows something the checklist would flag wins. What a linter or an automated check already enforces is not repeated here.

Capitalised words (Ticket, Spec, Roadmap, ADR, Small change, Implement) are terms of the KWB AI Development Method; its glossary is at https://github.com/semaplus/ai-development-framework/blob/main/CONTEXT.md. Two of them matter here: **Mock data** is made-up data, shaped like the real thing, stored in this repo and the only data on the development server. **Real data** is measured, operational, personal or partner data; it is never on the development server and never given to Claude.

## Names and terms

- Code uses the terms of the project glossary (`CONTEXT.md`), one name per concept, in functions, variables, columns, files and messages. A new concept gets a glossary entry before it gets a name in the code.
- Names say what a thing is, not how it is stored or computed.

## Structure

- Match the style of the surrounding file. A Ticket does not change a file's style on the way; a change of style is proposed as its own piece of work in the Roadmap. A new file follows the style the ADRs in `docs/adr/` describe or, where they say nothing, the newest files in the same folder.
- Code that takes a decision the ADRs do not cover is a finding: the decision belongs in an ADR, the Spec or the Roadmap entry, not quietly in the code.
- A function's result follows from its arguments. Reading the clock, settings or files happens in a few named places, not spread through the code.

## Data

- Tests and examples use the Mock data in the repo. No real measured, operational or personal value, and no path to such data, appears in code or tests. Code may take a data path as an argument; it never has one built in.
- Nothing a user needs to see is only printed to a console or a log; it reaches a file, a screen or a return value.
- Results stay the same for the same inputs. No timestamp, random draw, machine detail or language-and-number-format setting goes into a result unless the Spec, or the Roadmap entry of a Small change, asks for it, and then in one named place.

## Tests

- A test checks behaviour the way a user or the next module sees it, not internal details. A reader can tell from the test which behaviour it protects.
- A test that compares against an expected number says where the number comes from and how far off is still correct.

## Messages and comments

- A message to a user says what was wrong and what to do next, in the glossary's words.
- Comments say why, not what. If the code needs a comment to say what it does, the names are wrong.
- Text for people outside the team is written in plain language (`kwb-plain-language-review`).

## Changing this file

- Add a rule when `code-review` or `/retro` finds a mistake that only a person's judgement could catch. If an automated check could catch it, build the check instead.
- Remove a rule once a check enforces it.
