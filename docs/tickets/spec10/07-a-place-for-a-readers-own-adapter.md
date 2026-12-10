# 07: A place for a reader's own Adapter

**Spec:** C10 — Sample external agent (`docs/specs/C10-sample-external-agent.md`) · **Implementation Decisions:** 8 · **Acceptance criteria:** none of its own; it serves Spec C12

**What to build:** The reader of the README quick start can write an Adapter and compare it with the reference. The program serves, when the file exists, an Adapter from one named file in a folder set aside for the reader, at the Base address `/my-adapter`. The folder holds a starting file with the function to fill in and nothing else.

**Blocked by:** 02 (The minimal Adapter).

**Status:** ready-for-agent

- [ ] The folder set aside for the reader holds one starting file with the function to fill in, and nothing else.
- [ ] When the file holds a working Adapter, `POST /my-adapter/turn` answers through it.
- [ ] When the file does not exist, the program starts and serves the agent and the other two Adapters as before.
- [ ] The program picks up a change to that file without a new build of the container.
- [ ] A test puts the minimal Adapter's mapping into the file and gets an answer that passes the Adapter schema.
