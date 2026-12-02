"""The stall safety net (app/calls/stall.py): a question for the user when the agent said it
would check but never called ask_user. All data is fake."""

import asyncio
from datetime import UTC, datetime
from typing import Any

import psycopg
import pytest

from app.calls.stall import open_stalled_question, open_stalled_questions, says_checking
from app.calls_lock import lock_call
from app.events import append_event
from tests.calls_helpers import (
    ask_body,
    call_status,
    event_rows,
    make_app,
    outbox_rows,
    ping_rows,
    seed_call,
)
from tests.conftest import FreshCall, SupabaseEnv
from tests.test_webhooks import post, serve

# --- which agent lines promise to check ------------------------------------------------------


def test_says_checking_on_the_lines_seen_on_calls() -> None:
    for line in (
        "Let me check with Hokey on that.",
        "1 moment.",
        "One moment, please.",
        "I'm checking with Alex now.",
        "I’ll just check with Alex.",
        "Let me confirm that with Alex.",
        "Bear with me.",
        "Hold on a sec.",
    ):
        assert says_checking(line), line


def test_says_checking_ignores_ordinary_lines() -> None:
    for line in (
        "Delivery, please.",
        "It's under Alex.",
        "Great, see you then.",
        "Can you check if the cake is nut free?",  # asks the business to check, not the user
        "Thanks for checking.",
    ):
        assert not says_checking(line), line


# --- the sweeper pass on a live call ---------------------------------------------------------


async def add_line(db: str, call: FreshCall, role: str, text: str, seconds_ago: float) -> None:
    """A final transcript line that reached the backend ``seconds_ago``."""
    async with await psycopg.AsyncConnection.connect(db) as conn:
        async with conn.transaction():
            event = await append_event(
                conn,
                call_id=call.call_id,
                type="transcript.final",
                source="vapi",
                payload={"role": role, "text": text, "source_start_ts": None},
                occurred_at=datetime.now(UTC),
            )
            assert event is not None
            await conn.execute(
                "update public.call_events set received_at = now() - make_interval(secs => %s)"
                " where event_id = %s",
                (seconds_ago, event.event_id),
            )


async def sweep(db: str, call: FreshCall) -> bool:
    """One safety-net pass on ``call``, as the sweeper runs it (call lock held)."""
    async with await psycopg.AsyncConnection.connect(db) as conn, conn.transaction():
        await lock_call(conn, call.call_id)
        return await open_stalled_question(conn, call.call_id)


async def stalled_call(db: str, *, agent_ago: float = 8) -> FreshCall:
    """The real call that dropped: the business asks for the address, the agent promises to
    check and goes quiet."""
    call = seed_call(db)
    await add_line(db, call, "business", "Can I have your address?", agent_ago + 2)
    await add_line(db, call, "agent", "Let me check with Hokey on that.", agent_ago + 1)
    await add_line(db, call, "agent", "1 moment.", agent_ago)
    return call


def controls(found: list[dict[str, Any]], kind: str) -> list[dict[str, Any]]:
    return [o for o in found if o["lane"] == "control" and o["kind"] == kind]


@pytest.mark.db
def test_a_silent_promise_to_check_opens_a_question_for_the_user(
    supabase_env: SupabaseEnv,
) -> None:
    db = supabase_env.db_url

    async def scenario() -> None:
        call = await stalled_call(db)
        assert await sweep(db, call)
        (ping,) = await ping_rows(db, call)
        assert ping["state"] == "open"
        assert ping["kind"] == "decision"
        assert ping["question"] == (
            'They asked: "Can I have your address?" What should your agent tell them?'
        )
        assert "check with Alex" in ping["reason"]
        assert await call_status(db, call) == "waiting_on_you"
        assert "ping.opened" in [t for t, _ in await event_rows(db, call)]
        found = await outbox_rows(db, call)
        assert controls(found, "filler"), "the business hears 'still checking' while it waits"
        assert [o for o in found if o["lane"] == "notify"], "the user gets a push"
        (told,) = controls(found, "instruction")
        message = told["payload"]["message"]
        assert message["triggerResponseEnabled"] is False
        assert "the system asked them for you" in message["message"]["content"]

    asyncio.run(scenario())


@pytest.mark.db
def test_a_stall_is_handled_once(supabase_env: SupabaseEnv) -> None:
    db = supabase_env.db_url

    async def scenario() -> None:
        call = await stalled_call(db)
        assert await sweep(db, call)
        assert not await sweep(db, call)
        assert len(await ping_rows(db, call)) == 1

    asyncio.run(scenario())


@pytest.mark.db
def test_no_question_while_the_agent_may_still_be_calling_ask_user(
    supabase_env: SupabaseEnv,
) -> None:
    db = supabase_env.db_url

    async def scenario() -> None:
        call = await stalled_call(db, agent_ago=1)  # under STALL_AFTER_S
        await sweep(db, call)
        assert await ping_rows(db, call) == []

    asyncio.run(scenario())


@pytest.mark.db
def test_no_question_when_the_agent_did_ask(supabase_env: SupabaseEnv) -> None:
    db = supabase_env.db_url
    call = seed_call(db)

    async def scenario() -> None:
        await add_line(db, call, "business", "Can I have your address?", 12)
        async with serve(make_app(db)) as client:
            _, body = ask_body(call, question="What address should I give?")
            assert (await post(client, body)).status_code == 200
        await add_line(db, call, "agent", "Let me check with Alex on that.", 8)
        await sweep(db, call)
        (ping,) = await ping_rows(db, call)
        assert ping["question"] == "What address should I give?"

    asyncio.run(scenario())


@pytest.mark.db
@pytest.mark.parametrize(
    ("lines", "status"),
    [
        # The agent answered; it didn't promise to check.
        (
            [("business", "Can I have your address?", 10), ("agent", "It's 1 Main St.", 8)],
            "talking",
        ),
        # The business spoke last: it's the agent's turn, not a stall.
        ([("agent", "One moment.", 10), ("business", "Sure, take your time.", 8)], "talking"),
        # Paused by the user: the pause reassurance covers the silence.
        ([("business", "Can I have your address?", 10), ("agent", "1 moment.", 8)], "on_hold"),
    ],
)
def test_no_question_otherwise(
    supabase_env: SupabaseEnv, lines: list[tuple[str, str, float]], status: str
) -> None:
    db = supabase_env.db_url
    call = seed_call(db, status=status)

    async def scenario() -> None:
        for role, text, ago in lines:
            await add_line(db, call, role, text, ago)
        await sweep(db, call)
        assert await ping_rows(db, call) == []

    asyncio.run(scenario())


@pytest.mark.db
def test_the_sweeper_pass_finds_a_stalled_call_among_recent_ones(supabase_env: SupabaseEnv) -> None:
    from psycopg_pool import AsyncConnectionPool

    db = supabase_env.db_url

    async def scenario() -> None:
        call = await stalled_call(db, agent_ago=6)
        async with AsyncConnectionPool(db, min_size=1, max_size=2, open=False) as pool:
            await open_stalled_questions(pool)
        assert len(await ping_rows(db, call)) == 1

    asyncio.run(scenario())
