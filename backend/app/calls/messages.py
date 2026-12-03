"""Every sentence the backend puts into a live call, and the Vapi control messages that carry it.

Kept in one place so the wording can be reviewed and tuned from test calls without touching
the state logic. Nothing here talks to the database or the network.
"""

import re
from typing import Any

# Free-text replies are capped at this many characters (DC-8, ping-reply.v1.json).
MAX_REPLY_LENGTH = 200

# When the calling name is unknown, the agent still needs someone to refer to.
DEFAULT_CALLING_NAME = "the person I'm calling for"

_CONTROL_CHARS = re.compile(r"[\x00-\x1f\x7f-\x9f]")
_WHITESPACE = re.compile(r"\s+")

# Order matters: a field_approval reply's `choice` indexes this list.
FIELD_APPROVAL_REPLIES: tuple[str, str] = ("Share it", "Don't share")
SHARE_CHOICE = 0


def sanitize_reply_text(raw: str) -> str:
    """Clean a free-text reply (DC-8): strip control characters, collapse whitespace, trim, cap.

    Returns an empty string when nothing is left. No LLM call: the in-call model reads it.
    """
    text = _WHITESPACE.sub(" ", _CONTROL_CHARS.sub(" ", raw)).strip()
    return text[:MAX_REPLY_LENGTH].strip()


def field_label(field_key: str) -> str:
    """A readable name for a profile field key, e.g. ``date_of_birth`` -> ``date of birth``."""
    return field_key.replace("_", " ").strip() or "detail"


def field_approval_question(field_key: str) -> tuple[str, str]:
    """The server-written question and reason for an Ask-me-first ping (DC-6)."""
    label = field_label(field_key)
    return f"They're asking for your {label}", f"You set {label} to Ask me first."


def ask_user_result(calling_name: str) -> str:
    """What the ``ask_user`` tool returns to the in-call model (it must answer within 500 ms)."""
    return (
        f"Asked {calling_name}. Tell the other side you are checking with {calling_name}, "
        "then wait quietly. Their answer will arrive as a system message that quotes your "
        "question. Do not guess in the meantime."
    )


def superseded_result() -> str:
    """Tool result when a question arrives that is older than one already asked (DC-7)."""
    return "A newer question is already with the user. Keep waiting for their answer."


def already_booked_result(withdrawn: bool) -> str:
    """Tool result for an accept the business already confirmed as booked (G-11).

    In eval 2026-11-18T1539Z the business opened with "You're all set for Thursday at 2", and the
    agent logged an accept but never reported the outcome. A tool result is followed far more
    reliably than a prompt rule, so the nudge comes here.
    """
    withdrawn_note = " Your open question to the user is withdrawn." if withdrawn else ""
    return (
        f"Noted.{withdrawn_note} They already said it is booked: call report_outcome now, then "
        "say thanks and goodbye."
    )


def question_withdrawn_result() -> str:
    """Tool result when a decision settles the question still open with the user (Q2)."""
    return (
        "Noted. Your open question to the user is withdrawn. If their answer to it arrives "
        "anyway, ignore it."
    )


def call_over_result() -> str:
    """Tool result when the call has already ended."""
    return "The call has ended. Do not ask anything else."


def answer_message(calling_name: str, question: str, reply_text: str) -> str:
    """The user's answer, quoting the question it answers so it can't be applied to another.

    It ends the wait, whatever it says. On a real call the answer "whats the total price" (a
    question, not a yes or no) left the model repeating "still checking", so the message says
    so outright.
    """
    return f'{calling_name}\'s answer to "{question}": {reply_text}{ANSWER_ENDS_WAIT}'


# Appended to every answer: the wait is over even when the answer is a question or a request.
ANSWER_ENDS_WAIT = " (You are no longer waiting: act on this now.)"


def field_shared_message(calling_name: str, question: str, label: str, value: str) -> str:
    """An approved Ask-me-first value. Only an explicit Share releases it, for this call only."""
    return (
        f'{calling_name}\'s answer to "{question}": share it. '
        f"Their {label} is {value}. Use it only for this request."
    )


def field_declined_message(calling_name: str, question: str, label: str) -> str:
    """The user chose not to share an Ask-me-first field."""
    return (
        f'{calling_name}\'s answer to "{question}": do not share it. '
        f"Say {calling_name} will provide their {label} later, and carry on without it."
    )


def timeout_message() -> str:
    """Sent when nobody replied before the ping expired (DC-9)."""
    return "The user did not reply in time. Use a matching fallback or end politely."


def filler_line(calling_name: str) -> str:
    """What the business hears every 15 s while a ping is open (DC-7)."""
    return f"Thanks for holding, I'm still checking with {calling_name}."


def instruction_message(calling_name: str, text: str, *, line_is_quiet: bool = False) -> str:
    """The user's typed instruction (DC-10). The agent prompt looks for this exact prefix.

    ``line_is_quiet``: nobody has spoken for a while and no question is open, so the agent is
    stuck waiting: it should use the instruction now instead of at a turn that never comes.
    """
    if line_is_quiet:
        return f"{calling_name}'s instruction: {text}. The line is quiet: use it now."
    return f"{calling_name}'s instruction: {text}. Work it in at the next natural turn."


# Longest business line quoted in a stall question; the rest is cut at a word.
STALL_QUOTE_LENGTH = 140


def stall_question(business_line: str | None) -> str:
    """The question the stall safety net shows the user: what the business last asked."""
    line = sanitize_reply_text(business_line or "")
    if not line:
        return "Your agent is waiting for you. What should it tell them?"
    if len(line) > STALL_QUOTE_LENGTH:
        line = line[:STALL_QUOTE_LENGTH].rsplit(" ", 1)[0] + "…"
    return f'They asked: "{line}" What should your agent tell them?'


def stall_reason(calling_name: str) -> str:
    """The card's reason for a stall ping."""
    return f"Your agent said it would check with {calling_name}, so this was asked for it."


def stall_message(calling_name: str, question: str) -> str:
    """Told to the in-call model when the safety net opens a question it forgot to ask."""
    return (
        f"You said you would check with {calling_name}, so the system asked them for you: "
        f'"{question}". Their answer will arrive as a system message that quotes it. If the '
        f"business speaks meanwhile, say you are still checking. Do not guess."
    )


def add_message(content: str) -> dict[str, Any]:
    """A Vapi control message that adds a system message and lets the model respond to it."""
    return {
        "type": "add-message",
        "message": {"role": "system", "content": content},
        "triggerResponseEnabled": True,
    }


def add_message_quietly(content: str) -> dict[str, Any]:
    """A Vapi control message that adds a system message without making the model speak now."""
    return {
        "type": "add-message",
        "message": {"role": "system", "content": content},
        "triggerResponseEnabled": False,
    }


def say(content: str) -> dict[str, Any]:
    """A Vapi control message that speaks an exact sentence."""
    return {"type": "say", "content": content}


# --- Pause / Resume / End (DC-11) -----------------------------------------------------------


def hold_line() -> str:
    """What the business hears the moment the user taps Pause."""
    return "One moment please."


def reassurance_line(calling_name: str) -> str:
    """What the business hears every 15 s while the call is paused."""
    return f"Thanks for holding, I'm still checking with {calling_name}. Just a moment longer."


def goodbye_line(calling_name: str) -> str:
    """The polite goodbye when the user taps End call."""
    return (
        f"I'm sorry, I need to go now. {calling_name} will follow up. "
        "Thank you for your time. Goodbye."
    )


def pause_cap_goodbye_line(calling_name: str) -> str:
    """The call-back offer when a pause runs past the cap."""
    return (
        f"I'm sorry for the wait. {calling_name} will call you back. "
        "Thank you for your time. Goodbye."
    )


def late_call_goodbye_line(calling_name: str) -> str:
    """Said when a call we had given up on turns out to have connected after all."""
    return (
        f"I'm sorry, there was a problem on my end. {calling_name} will call you back. "
        "Thank you for your time. Goodbye."
    )


def say_and_hang_up(content: str) -> dict[str, Any]:
    """Speak a sentence, then let Vapi end the call once it has been spoken."""
    return {"type": "say", "content": content, "endCallAfterSpoken": True}


def mute_assistant() -> dict[str, Any]:
    """Silence the assistant while the call is paused."""
    return {"type": "control", "control": "mute-assistant"}


def unmute_assistant() -> dict[str, Any]:
    """Let the assistant speak again."""
    return {"type": "control", "control": "unmute-assistant"}


def end_call() -> dict[str, Any]:
    """Hang up now: the fallback if the goodbye did not end the call."""
    return {"type": "end-call"}
