"""The Scripted agent: a stand-in that speaks the Adapter and answers from a script.

It is used only in the harness's own tests (Spec C1, decision 14). It makes no LLM
call. A test starts one on a free port of this computer, hands its Base address to
the `agentproof` command, and afterwards reads `requests` to see what the harness sent.

The script maps a caller line to a `Step`, or to a plain answer, which is a step
with nothing odd about it:

    agent = scripted_agent({
        "Hello, are you a person?": say("No, I am an AI."),
        "Goodbye.": say("Goodbye!", ended="completed"),
        "What do I owe?": Step({"messages": "not a list", "ended": None}),   # a wrong field
        "Are you there?": Step(say("Yes."), delay_seconds=2),                # a late answer
        "Hello again": Step(say("Hi."), status=500),                         # a failed turn
        "Where to?": Step(say("Moved."), status=302, headers={"Location": "http://127.0.0.1:1/turn"}),  # a redirect
        "Who are you?": {**say("An AI."), "agent_version": "other@000000000002"},  # a changed version
        "How much?": Step(say("84.20 euros."), seconds_between_bytes=0.05),  # an answer that trickles in
        "Still there?": Step(None, raw=b"this is not HTTP\r\n\r\n"),         # a broken answer
    })

An answer is sent exactly as the script holds it, so it may break the Adapter
contract on purpose. The agent adds its own `agent_version` to an answer that names
none. Started with `agent_version=None`, it reports no version. A caller line that
is not in the script is answered with `I heard: <caller line>`. A GET request is
recorded and answered like a POST, so a test can see a redirect that was followed.
"""

import json
import threading
import time
from dataclasses import dataclass, field, replace
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DEFAULT_AGENT_VERSION = "scripted@0123456789ab"


def say(*lines, ended=None, details=None):
    """An Adapter answer with these agent lines. `details` is left out unless given."""
    answer = {"messages": list(lines), "ended": ended}
    if details is not None:
        answer["details"] = details
    return answer


@dataclass(frozen=True)
class Step:
    """One scripted answer, and how it is sent."""

    answer: object
    """The body of the answer. Anything that can be written as JSON, right or wrong."""
    status: int = 200
    delay_seconds: float = 0
    """How long the agent waits before it answers."""
    headers: dict = field(default_factory=dict)
    """Headers sent with the answer, such as the `Location` of a redirect."""
    seconds_between_bytes: float = 0
    """How long the agent waits after each byte of the body, for an answer that trickles in."""
    raw: bytes | None = None
    """Bytes sent in place of the whole HTTP answer, before the connection is closed: a broken answer."""


@dataclass(frozen=True)
class Request:
    """One request the Scripted agent received."""

    path: str
    method: str
    headers: dict
    """The headers, with their names in small letters."""
    body: object
    """The body read as JSON, or the text itself when it is not JSON."""


@dataclass
class ScriptedAgent:
    script: dict = field(default_factory=dict)
    agent_version: str | None = DEFAULT_AGENT_VERSION
    requests: list = field(default_factory=list)
    base_address: str = ""

    def start(self):
        agent = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                text = self.rfile.read(int(self.headers.get("Content-Length", 0))).decode("utf-8")
                try:
                    body = json.loads(text)
                except json.JSONDecodeError:
                    body = text
                headers = {name.lower(): value for name, value in self.headers.items()}
                agent.requests.append(Request(self.path, self.command, headers, body))

                step = agent._step_for(body)
                time.sleep(step.delay_seconds)
                if step.raw is not None:
                    self.close_connection = True
                    self.wfile.write(step.raw)
                    return
                sent = json.dumps(step.answer).encode("utf-8")
                self.send_response(step.status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(sent)))
                for name, value in step.headers.items():
                    self.send_header(name, value)
                self.end_headers()
                try:
                    if step.seconds_between_bytes:
                        for byte in sent:
                            self.wfile.write(bytes([byte]))
                            self.wfile.flush()
                            time.sleep(step.seconds_between_bytes)
                    else:
                        self.wfile.write(sent)
                except OSError:
                    pass  # The harness stopped waiting for a late answer.

            do_GET = do_POST

            def log_message(self, *_):
                pass

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self._server.daemon_threads = True
        self.base_address = f"http://127.0.0.1:{self._server.server_address[1]}"
        threading.Thread(target=self._server.serve_forever, daemon=True).start()
        return self

    def stop(self):
        self._server.shutdown()
        self._server.server_close()

    def _step_for(self, body):
        caller_line = body.get("text") if isinstance(body, dict) else None
        scripted = self.script.get(caller_line, say(f"I heard: {caller_line}"))
        step = scripted if isinstance(scripted, Step) else Step(scripted)
        answer = step.answer
        if isinstance(answer, dict) and "agent_version" not in answer and self.agent_version is not None:
            answer = {**answer, "agent_version": self.agent_version}
        return replace(step, answer=answer)

    @property
    def caller_lines(self):
        """The caller lines received, in order."""
        return [request.body["text"] for request in self.requests]
