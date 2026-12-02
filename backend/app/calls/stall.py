"""The stall safety net: a question for the user when the agent said it would check but never
asked (DC-7).

The prompt tells the agent to call ``ask_user`` before saying it is checking with the user, and
the "still checking" lines only play while a ping is open. A model that says "Let me check with
Alex on that. One moment." without calling the tool leaves the line silent, and Vapi hangs up
(``silence-timed-out``). Seen on a real call in December 2026: the business asked for the
delivery address, the agent said it would check, no ping opened and the call ended 40 s later.

The sweeper calls ``open_stalled_questions`` every pass. A call is stalled when all of these hold:

- it is Talking or In phone menu (not Waiting on you, which has an open ping, and not paused),
  and it is not ending;
- since the business last spoke, the agent's latest line says it is checking or asks the
  business to hold ("let me check", "checking with", "one moment"), ``says_checking``;
- no ping opened since the business last spoke;
- that agent line arrived at least ``STALL_AFTER_S`` ago and nobody has spoken since.

Then it opens a question that quotes what the business last said, through the same path as
``ask_user`` (``open_question``: ping, push, "still checking" lines), and tells the model that
the question was asked for it. A stall is handled once: the ping's id is built from the agent
line's event id, so a rerun finds it and does nothing.
"""

import logging
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

import psycopg
from psycopg import AsyncConnection
from psycopg_pool import AsyncConnectionPool

from app.calls import messages
from app.calls.ask import ASKABLE_STATUSES, open_question
from app.calls.store import (
    CONTROL_INSTRUCTION,
    calling_name,
    is_ending,
    queue_control,
)
from app.calls_lock import CallNotFound, lock_call

logger = logging.getLogger(__name__)

# How long the line must be silent after the agent's "let me check" before the net opens a
# question. Long enough for a tool call that is on its way, short of Vapi's silence timeout.
STALL_AFTER_S = 5.0
# How many of the call's latest events are read to find the business's last line.
RECENT_EVENTS = 40
# Only calls with speech this recent are looked at, newest first: a live call always has
# some, and a call whose end never reached the backend drops out instead of being read forever.
RECENT_SPEECH_S = 120

# The agent says it is checking with the user or asks the business to hold. Name-free on
# purpose: speech-to-text spells the user's name in many ways ("Hokey", "Hokie").
_CHECKING = re.compile(
    r"\b(?:"
    r"check(?:ing)?\s+with"
    r"|let\s+me\s+(?:just\s+)?(?:check|ask|confirm)"
    r"|i'?ll\s+(?:just\s+)?(?:check|ask|confirm)"
    r"|(?:one|1|a)\s+(?:moment|second|sec)"
    r"|bear\s+with\s+me"
    r"|hold\s+on"
    r")\b",
    re.IGNORECASE,
)


def says_checking(text: str) -> bool:
    """True if an agent line says it is checking with the user or asks the business to hold."""
    return _CHECKING.search(text.replace("’", "'")) is not None


@dataclass(frozen=True)
class Stall:
    """A stalled call: the agent line that promised to check, and what the business last said."""

    agent_event_id: UUID
    business_line: str | None


async def find_stall(conn: AsyncConnection[Any], call_id: UUID) -> Stall | None:
    """The call's stall, or None. Reads only the call's latest events; the caller decides on
    status, ending and locking."""
    found = await (
        await conn.execute(
            "select event_id, type, payload, received_at <= now() - make_interval(secs => %s)"
            " from public.call_events where call_id = %s order by seq desc limit %s",
            (STALL_AFTER_S, call_id, RECENT_EVENTS),
        )
    ).fetchall()
    latest: tuple[UUID, object, str, bool] | None = None  # the newest transcript line
    business_line: str | None = None
    for event_id, type_, payload, old_enough in found:  # newest first
        if type_ == "ping.opened":
            return None  # a question was asked since the business last spoke
        if type_ != "transcript.final" or not isinstance(payload, dict):
            continue
        role, text = payload.get("role"), payload.get("text")
        if not isinstance(text, str):
            continue
        if latest is None:
            latest = (event_id, role, text, bool(old_enough))
        if role == "business":
            business_line = text
            break
    if latest is None:
        return None
    event_id, role, text, old_enough = latest
    if role != "agent" or not old_enough or not says_checking(text):
        return None
    return Stall(agent_event_id=event_id, business_line=business_line)


def stall_ping_id(stall: Stall) -> str:
    """The ping's ``vapi_tool_call_id``: unique per agent line, so a stall is handled once."""
    return f"stall:{stall.agent_event_id}"


async def open_stalled_question(conn: AsyncConnection[Any], call_id: UUID) -> bool:
    """Open the safety-net question for a stalled call. The caller holds the call lock.
    Returns True if it opened one."""
    row = await (
        await conn.execute("select status from public.calls where id = %s", (call_id,))
    ).fetchone()
    if row is None or row[0] not in ASKABLE_STATUSES or await is_ending(conn, call_id):
        return False
    stall = await find_stall(conn, call_id)
    if stall is None:
        return False
    ping_id = stall_ping_id(stall)
    done = await (
        await conn.execute("select 1 from public.pings where vapi_tool_call_id = %s", (ping_id,))
    ).fetchone()
    if done is not None:
        return False
    name = await calling_name(conn, call_id)
    question = messages.stall_question(stall.business_line)
    await open_question(
        conn,
        call_id=call_id,
        kind="decision",
        field_key=None,
        question=question,
        reason=messages.stall_reason(name),
        replies=[],
        tool_call_id=ping_id,
        source_ts=datetime.now(UTC),
        paused=False,
        name=name,
    )
    await queue_control(
        conn,
        call_id,
        CONTROL_INSTRUCTION,
        {"message": messages.add_message_quietly(messages.stall_message(name, question))},
    )
    logger.warning("stall: opened a question for call %s the agent never asked", call_id)
    return True


async def open_stalled_questions(pool: AsyncConnectionPool[Any], limit: int = 50) -> int:
    """Open a question on every stalled live call. Never raises. Returns how many it opened."""
    try:
        async with pool.connection() as conn:
            live = await (
                await conn.execute(
                    "select c.id from public.calls c"
                    " join lateral (select max(e.received_at) as heard from public.call_events e"
                    "   where e.call_id = c.id and e.type = 'transcript.final') t on true"
                    " where c.status = any(%s) and c.ended_at is null"
                    " and t.heard > now() - make_interval(secs => %s)"
                    " order by t.heard desc limit %s",
                    (list(ASKABLE_STATUSES), RECENT_SPEECH_S, limit),
                )
            ).fetchall()
    except Exception:
        logger.exception("stall: could not read live calls")
        return 0
    opened = 0
    for (call_id,) in live:
        try:
            # A cheap look without the lock first, so a healthy call is never locked here.
            async with pool.connection() as conn:
                if await find_stall(conn, call_id) is None:
                    continue
            async with pool.connection() as conn, conn.transaction():
                await lock_call(conn, call_id)
                if await open_stalled_question(conn, call_id):
                    opened += 1
        except CallNotFound:
            continue
        except psycopg.OperationalError as exc:
            logger.warning("stall: transient error on call %s (%s)", call_id, type(exc).__name__)
        except Exception:
            logger.exception("stall: failed on call %s", call_id)
    return opened
