# 01: The Knowledge document format, and a wrong document stops the runtime

**Spec:** C4 — Knowledge search (`docs/specs/C4-knowledge-search.md`) · **Implementation Decisions:** 1, 2 (reading in and rejecting) · **Acceptance criteria:** 3

**What to build:** A Knowledge editor writes knowledge as Markdown files with a short YAML header that names the Subject, document type, language, valid-from date and company. The format is written down in a short guide in the docs, with one complete example, so the starter documents (C5) can be written before the search is built. When the runtime starts with Knowledge search switched on, it reads in every document in the folder the Agent definition names, and a wrongly written document stops it with a message that names the file and the field.

**Blocked by:** Spec C1, Ticket 03 (The runtime loads one Agent definition and answers a turn).

**Status:** ready-for-agent

- [ ] The guide in the docs describes the header fields `subject`, `type`, `language`, `valid_from`, `company` (all required) and `title` (optional), and holds one complete example.
- [ ] Every `.md` file in the documents folder and its subfolders is read in as a Knowledge document. Other files are ignored.
- [ ] A document without a Subject stops the runtime at start with a message that names the file and the missing field, and a non-zero exit code. The same holds for a missing `valid_from`, `language`, `type` and `company` (criterion 3).
- [ ] The same holds when the header is missing, a required field is empty, `valid_from` is not a date, or the file has no text.
- [ ] All problems in all files are listed before the runtime stops.
- [ ] Without `title`, the first heading is the document's title.
- [ ] With all documents written correctly, the runtime starts.
- [ ] The tests start the runtime on a throwaway folder with a few small test documents and read the exit code and the messages.
