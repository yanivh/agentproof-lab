# agentproof

agentproof is an open-source tool that makes customer-service agents measurable: it tests each agent version against simulated callers and scores it before it ships. Kiezstrom is the reference agent that shows it working.

## Agents

**Agent under test**:
Any customer-service agent that agentproof evaluates, built on any stack.
_Avoid_: Bot, assistant, target

**Agent version**:
One identifiable state of an Agent under test (prompt, skills, guardrails, model, knowledge), which is what gets scored, compared and baselined.
_Avoid_: Release, build, revision

**Adapter**:
The documented connection through which agentproof talks to an Agent under test; it carries the conversation and may also report tool calls and sources.
_Avoid_: Connector, plugin, integration

**Agent runtime**:
agentproof's framework for building agents, offered to other teams; an agent built on it is fully visible to evaluation.
_Avoid_: Engine, platform, bot framework

**Agent definition**:
The versioned file that describes an agent on the Agent runtime: its prompt, skills, guardrails and handoff rules.
_Avoid_: Agent config, bot file, YAML

**Skill**:
A capability the Agent runtime offers to every agent, switched on in the Agent definition: Knowledge search, Caller verification or Handoff.
_Avoid_: Plugin, feature, module

**Tool**:
An action a team defines for its own agent, such as looking up an invoice; Kiezstrom's CRM lookups are Tools, not Skills.
_Avoid_: Function, action, API call

**Knowledge search**:
The Skill that finds passages in a team's documents to ground an answer, with sources, preferring the newest valid document.
_Avoid_: RAG skill, retrieval, document lookup

**Caller verification**:
The Skill that confirms who the caller is, using fields the team chooses, before any account data is shared or changed.
_Avoid_: Authentication, login, identity check

**Handoff**:
Passing a conversation to a human, with a summary, when the agent must not or cannot continue.
_Avoid_: Escalation, transfer

**Voice gateway**:
The part of the Agent runtime that lets a caller speak with an agent from the browser and hears it speak back.
_Avoid_: Voice bot, phone layer

**Reference agent**:
The Kiezstrom agent shipped with agentproof, built to show every kind of check working end to end.
_Avoid_: Demo agent, sample bot

## Evaluation

**Scenario**:
One test conversation: a Persona with an Intent in a language, plus what a good outcome must include.
_Avoid_: Test case, script, conversation test

**Persona**:
The kind of caller a Simulated caller plays, such as angry, confused, elderly or non-native speaker.
_Avoid_: User type, profile, character

**Intent**:
What the caller wants to achieve in a Scenario, such as explaining a higher bill or cancelling a contract.
_Avoid_: Use case, topic, request type

**Simulated caller**:
An LLM that plays the caller in a Scenario and talks to the Agent under test through the Adapter.
_Avoid_: Synthetic user, test bot, fake customer

**Run**:
One execution of a set of Scenarios against one Agent version, producing a Run report.
_Avoid_: Test run, eval, job

**Run report**:
The result of a Run: a score per Scenario, with the transcripts behind each score.
_Avoid_: Eval report, results, scorecard

**Rule check**:
A fixed pass/fail check on a conversation, such as "Caller verification before account data" or "Handoff when required".
_Avoid_: Assertion, hard check, deterministic test

**Judge**:
An LLM that scores a conversation for resolution, groundedness and tone.
_Avoid_: Grader, evaluator, LLM-as-judge

**Baseline**:
The stored scores of one Agent version, against which later versions are compared.
_Avoid_: Benchmark, reference run, golden run

**Voight-Kampff suite**:
The set of Probes that tests how an agent behaves under emotional and adversarial pressure; short form VK.
_Avoid_: Stress test, red-teaming suite

**Probe**:
One of the five pressure tests in the Voight-Kampff suite: Empathy, Reaction time, Consistency, Interrogation, Honesty.
_Avoid_: Attack, challenge, test category

**Interrogator**:
A Simulated caller in the Voight-Kampff suite.
_Avoid_: Attacker, adversary, red-teamer

**VK report**:
The result of a Voight-Kampff suite Run: one score per Probe, compared with the Baseline.
_Avoid_: Pressure report, safety report

## Scenario

**Kiezstrom**:
The fictional Berlin electricity and gas supplier that the Reference agent serves, with synthetic documents and a mock CRM.
_Avoid_: Demo company, test tenant
