"""The Adapter client: sends one caller line to an Agent under test (ADR-0004; Spec C1, decision 2).

This is the harness's only way to an agent, the Reference agent included.
"""

import http.client
import json
import threading
import time
import urllib.error
import urllib.request
from dataclasses import dataclass

# The value of the header `Agentproof-Adapter`: 0 until the MVP 1 release, 1 from then on.
ADAPTER_VERSION = "0"


class _NoRedirects(urllib.request.HTTPRedirectHandler):
    """Never follow a redirect: it would send the headers, secrets included, to another address."""

    def redirect_request(self, *_):
        return None  # The 3xx answer then comes back as a status that is not 200.


_opener = urllib.request.build_opener(_NoRedirects)


class TurnFailed(Exception):
    """The agent gave no answer that can be read. The message says why, without a full stop."""


class AgentUnreachable(TurnFailed):
    """Nothing answers at the Base address. The message is the cause, without a full stop."""


@dataclass(frozen=True)
class Answer:
    """What came back for one turn."""

    body: object
    """The answer as the agent sent it, read from JSON. It is not checked against the contract here."""
    round_trip_ms: float
    """The time from sending the caller line to receiving the answer."""


def send_turn(base_address, conversation_id, text, *, headers=None, time_limit_seconds=120):
    """Send `POST <base address>/turn` once and return the answer.

    A turn is never sent twice, because the agent keeps state. `headers` are sent
    as they are, next to the Adapter's own. A redirect is not followed: it is a
    failed turn, like any other status that is not 200.

    The time limit holds for the whole turn, from sending the caller line to the last
    byte of the answer. An agent that sends its answer slowly is cut off like one that
    sends nothing.
    """
    request = urllib.request.Request(
        base_address.rstrip("/") + "/turn",
        data=json.dumps({"conversation_id": conversation_id, "text": text}).encode("utf-8"),
        headers={**(headers or {}), "Content-Type": "application/json", "Agentproof-Adapter": ADAPTER_VERSION},
        method="POST",
    )
    late = f"the agent did not answer within {time_limit_seconds:g} seconds"
    # The standard library can limit only each step on the connection, not the whole exchange.
    # So the exchange runs beside this thread, which waits for it no longer than the time limit.
    outcome = []

    def exchange():
        try:
            outcome.append(_exchange(request, time_limit_seconds))
        except Exception as error:
            outcome.append(error)

    started = time.perf_counter()
    waiting = threading.Thread(target=exchange, daemon=True)
    waiting.start()
    waiting.join(time_limit_seconds)
    if not outcome:
        # The exchange is left to itself. It ends with the command, or sooner when the agent stops sending.
        raise TurnFailed(late)
    round_trip_ms = round((time.perf_counter() - started) * 1000, 1)
    (sent,) = outcome
    if isinstance(sent, TimeoutError):
        raise TurnFailed(late) from sent
    if isinstance(sent, Exception):
        raise sent
    try:
        body = json.loads(sent)
    except ValueError as error:
        raise TurnFailed("the answer is not valid JSON") from error
    return Answer(body, round_trip_ms)


def _exchange(request, time_limit_seconds):
    """Send the request and return the bytes of the answer's body.

    Raises `TimeoutError` when one step on the connection takes longer than the time limit.
    """
    try:
        with _opener.open(request, timeout=time_limit_seconds) as response:
            sent = response.read()
            if response.status != 200:
                raise TurnFailed(f"the agent answered with HTTP status {response.status}")
            return sent
    except urllib.error.HTTPError as error:
        raise TurnFailed(f"the agent answered with HTTP status {error.code}") from error
    except (OSError, ValueError, http.client.HTTPException) as error:
        cause = getattr(error, "reason", None) or error
        # The agent was reached and took the caller line, and what came back is no HTTP answer.
        if isinstance(cause, http.client.RemoteDisconnected):
            raise TurnFailed("the agent closed the connection without an answer") from error
        if isinstance(cause, http.client.IncompleteRead):
            raise TurnFailed("the answer was cut off before its end") from error
        if isinstance(cause, http.client.HTTPException):
            raise TurnFailed("the answer is not valid HTTP") from error
        if isinstance(cause, TimeoutError):
            raise TimeoutError() from error
        why = getattr(cause, "strerror", None) or str(cause)
        if isinstance(error, (urllib.error.URLError, ValueError)):
            # The caller line was never handed over: no agent at the address, or an address that is none.
            raise AgentUnreachable(why) from error
        raise TurnFailed(why) from error
