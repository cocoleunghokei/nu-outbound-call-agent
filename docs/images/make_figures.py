"""Generate the two figures in docs/tech-doc-during-call.md as HTML pages with inline SVG.

Usage:
    python3 docs/images/make_figures.py OUT_DIR

It writes OUT_DIR/tech-doc-fe-be-communication.html and OUT_DIR/tech-doc-call-timeline.html.
Render each page to a PNG at 2x (1344 px wide) with any headless browser: set the viewport's
device scale factor to 2, open the page, and screenshot the element ``#fig``. Then copy the PNG
over the one in docs/images/. Keep the figures in step with the code: every label here was
checked against main on 2026-12-05 (calls/pings.py, calls/commands.py, calls/ask.py,
calls/assistant.py, live-call/useRealCall.ts).
"""

import sys
from html import escape
from pathlib import Path

FONT = "Inter, 'Ubuntu Sans', 'DejaVu Sans', sans-serif"
INK = "#1c1d21"
MUTED = "#55565c"
LINE = "#c9c7be"
ARROW = "#b5b3a8"
BLUE = "#2f6fd1"
BLUE_FILL = "#e6eff9"

PAGE = """<!doctype html><html><head><meta charset="utf-8">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600&display=swap">
<style>body{{margin:0;background:#fff}} #fig{{display:inline-block;background:#fff}}
svg text{{font-family:{font}}}</style></head><body><div id="fig">{svg}</div></body></html>"""


def text(x, y, s, size=13, weight=400, color=INK, anchor="start"):
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{color}" '
        f'text-anchor="{anchor}">{escape(s)}</text>'
    )


def box(x, y, w, h, title, lines, strong=False, dashed=False):
    stroke = BLUE if strong else LINE
    fill = BLUE_FILL if strong else "#ffffff"
    dash = ' stroke-dasharray="6 4"' if dashed else ""
    width = 2 if strong else 1.5
    parts = [
        (
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="{width}"{dash}/>'
        )
    ]
    cx = x + w / 2
    top = y + 26 if lines else y + h / 2 + 5
    parts.append(text(cx, top, title, 14.5, 600, INK if not dashed else MUTED, "middle"))
    for i, line in enumerate(lines):
        parts.append(text(cx, top + 21 + i * 18, line, 12.5, 400, MUTED, "middle"))
    return "".join(parts)


def path(d, start=False, end=True, dashed=False):
    markers = (' marker-start="url(#head)"' if start else "") + (
        ' marker-end="url(#head)"' if end else ""
    )
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    return f'<path d="{d}" fill="none" stroke="{ARROW}" stroke-width="1.5"{markers}{dash}/>'


DEFS = (
    '<defs><marker id="head" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" '
    f'markerHeight="8" orient="auto-start-reverse"><path d="M0,1 L9,5 L0,9 z" fill="{ARROW}"/>'
    "</marker></defs>"
)


def labels(x, y, lines, anchor="start", size=12.5, color=MUTED):
    return "".join(text(x, y + i * 17, s, size, 400, color, anchor) for i, s in enumerate(lines))


def fe_be() -> str:
    w, h = 672, 690
    p = [DEFS, f'<rect width="{w}" height="{h}" fill="#fff"/>']
    p.append(
        text(
            20,
            34,
            "Browser sends over REST; live updates come back through Supabase Realtime",
            15.5,
            600,
        )
    )
    # boxes
    p.append(
        box(
            176,
            62,
            320,
            76,
            "Web app (browser)",
            ["Transcript, status pill, ping card,", "instruction box, Pause / Resume / End"],
            strong=True,
        )
    )
    p.append(box(20, 178, 150, 80, "Supabase", ["Auth · Postgres", "Realtime"]))
    p.append(box(502, 178, 150, 80, "Web Push", ["not built"], dashed=True))
    p.append(
        box(
            176,
            300,
            320,
            80,
            "Backend (FastAPI on Railway)",
            ["Webhook ingress, code gates, sweeper,", "45 s ping clock, control lane"],
            strong=True,
        )
    )
    p.append(
        box(
            116,
            488,
            440,
            80,
            "Vapi (voice platform)",
            [
                "Twilio line · DeepSeek deepseek-flash · Deepgram · voice Clara",
                "tools: ask_user, report_decision, report_outcome, endCall",
            ],
        )
    )
    p.append(box(246, 622, 180, 46, "Business (phone)", []))
    # browser <-> backend
    p.append(path("M336,138 L336,298"))
    p.append(
        labels(
            346,
            190,
            ["HTTPS REST + JWT", "start call, reply,", "instruction, pause,", "resume, end"],
        )
    )
    # supabase <-> browser (sign in, first load, live rows)
    p.append(path("M40,178 L40,100 L174,100", start=True))
    p.append(labels(50, 124, ["sign in, first load;", "Realtime: new rows,", "open tab only"]))
    # backend -> supabase (writes call_events)
    p.append(path("M176,340 L40,340 L40,260"))
    p.append(
        labels(
            20,
            362,
            [
                "writes call_events:",
                "transcript, status, pings,",
                "decisions, call ended",
                "(DC-3, DC-8, DC-14)",
            ],
        )
    )
    # push note
    p.append(
        labels(510, 284, ["Pings and the call-ended", "notice reach an open", "tab only."], size=12)
    )
    # backend -> vapi, vapi -> backend
    p.append(path("M290,380 L290,486"))
    p.append(
        labels(
            282,
            440,
            ["start: POST /call", "control URL: say, add-message,", "mute / unmute, end-call"],
            anchor="end",
        )
    )
    p.append(path("M382,488 L382,382"))
    p.append(labels(392, 440, ["webhooks: transcript, status,", "tool calls, end-of-call report"]))
    # vapi <-> business
    p.append(path("M336,568 L336,620", start=True))
    p.append(labels(346, 598, ["voice call"]))
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{"".join(p)}</svg>'


# ---------------------------------------------------------------- timeline

CORAL, CORAL_FILL = "#e8673f", "#fbe0d6"
AMBER, AMBER_FILL = "#e9b022", "#fdf0cc"
DIAMOND = "#c4c2b8"
RED = "#d23b34"


def timeline() -> str:
    w = 672
    x0, x1, tmax = 290, 640, 200.0

    def sx(t: float) -> float:
        return x0 + (x1 - x0) * t / tmax

    p = [f'<rect width="{w}" height="100%" fill="#fff"/>']
    p.append(text(20, 32, "Call timeline: pausing while the agent waits for your answer", 17, 600))
    intro = [
        "When an offer breaks your rules, the agent first asks the business once for something that fits.",
        "If nothing fits, it pings you and holds the line. You have 45 s to reply.",
        "Pause freezes the 45 s countdown, and Resume restarts it from where it stopped.",
        "While paused, the agent reassures the business every 15 s. After 2 min paused, it says",
        "you'll call back and ends the call.",
    ]
    p.append(labels(20, 58, intro, size=13, color=INK))
    p.append(
        text(
            20,
            160,
            "Example doctor call: brief “before 3pm”, backup “Fri morning”. Seconds from dial.",
            12.5,
            400,
            MUTED,
        )
    )
    p.append(text(20, 177, "Times are illustrative targets, not measurements.", 12.5, 400, MUTED))
    axis_y = 206
    for t in range(0, 201, 25):
        p.append(text(sx(t), axis_y, f"{t} s", 12, 400, MUTED, "middle"))
    p.append(
        f'<line x1="{x0 - 6}" y1="{axis_y + 8}" x2="{x1 + 6}" y2="{axis_y + 8}" stroke="{LINE}"/>'
    )

    statuses = [
        ("Status: Dialing", [(0, 4)], CORAL, CORAL_FILL, False),
        ("Status: Talking", [(4, 50), (118, 150)], CORAL, CORAL_FILL, False),
        ("Status: Waiting on you (question open)", [(50, 70), (110, 118)], BLUE, BLUE_FILL, True),
        ("Status: On hold (you paused)", [(70, 110)], AMBER, AMBER_FILL, True),
    ]
    events = [
        ("Agent: AI and transcription disclosure", 5),
        ("Business: offers Thu 4pm", 40),
        ("Agent: asks for anything before 3pm", 42),
        ("Business: nothing before 3pm", 48),
        ("Agent: pings you, says it's checking", 50),
        ("Agent: still-checking line (15 s in)", 65),
        ("You: tap Pause (countdown freezes, 25 s left)", 70),
        ("Agent: reassurance (every 15 s while paused)", 85),
        ("Agent: reassurance", 100),
        ("You: tap Resume (countdown restarts)", 110),
        ("You: tap Ask for Fri", 118),
        ("Agent: asks for Fri (target: within 3 s)", 121),
        ("Business: confirms Fri 10am", 140),
        ("Agent: reads back, reports outcome, goodbye; Ended", 150),
    ]
    limits = [
        ("Limit: 45 s reply timeout (moved by the pause)", 135),
        ("Limit: 2 min pause cap, then call-back", 190),
    ]
    row = 23
    y = axis_y + 34
    grid_top = y - 16
    rows_svg = []
    for label, spans, stroke, fill, bold in statuses:
        rows_svg.append(text(20, y + 4, label, 13, 600 if bold else 400))
        for a, b in spans:
            rows_svg.append(
                f'<rect x="{sx(a)}" y="{y - 8}" width="{max(sx(b) - sx(a), 8)}" height="15" rx="5" '
                f'fill="{fill}" stroke="{stroke}" stroke-width="1.3"/>'
            )
        y += row
    sep1 = y - 12
    y += 4
    for label, t in events:
        rows_svg.append(text(20, y + 4, label, 13))
        cx = sx(t)
        rows_svg.append(
            f'<path d="M{cx},{y - 8} L{cx + 8},{y} L{cx},{y + 8} L{cx - 8},{y} z" fill="{DIAMOND}"/>'
        )
        rows_svg.append(text(cx + 13, y + 4, f"{t} s", 12, 400, MUTED))
        y += row
    sep2 = y - 12
    y += 4
    for label, t in limits:
        rows_svg.append(text(20, y + 4, label, 13))
        cx = sx(t)
        rows_svg.append(
            f'<path d="M{cx},{y - 8} L{cx + 8},{y} L{cx},{y + 8} L{cx - 8},{y} z" fill="#fff" '
            f'stroke="{RED}" stroke-width="1.6"/>'
        )
        anchor = "end" if t > 180 else "start"
        dx = -13 if anchor == "end" else 13
        rows_svg.append(text(cx + dx, y + 4, f"{t} s", 12, 400, MUTED, anchor))
        y += row
    grid_bottom = y - 12
    for t in range(0, 201, 25):
        p.append(
            f'<line x1="{sx(t)}" y1="{grid_top}" x2="{sx(t)}" y2="{grid_bottom}" stroke="#ebeae4"/>'
        )
    for s in (sep1, sep2):
        p.append(f'<line x1="20" y1="{s}" x2="{x1 + 10}" y2="{s}" stroke="#e3e1da"/>')
    p.extend(rows_svg)

    ly = y + 14
    legend = [
        ("rect", CORAL, CORAL_FILL, "Dialing / talking"),
        ("rect", BLUE, BLUE_FILL, "Waiting on you"),
        ("rect", AMBER, AMBER_FILL, "On hold (paused)"),
        ("diamond", DIAMOND, DIAMOND, "Event"),
        ("limit", RED, "#fff", "Limit"),
    ]
    lx = 20
    for kind, stroke, fill, name in legend:
        if kind == "rect":
            p.append(
                f'<rect x="{lx}" y="{ly - 9}" width="18" height="15" rx="4" fill="{fill}" stroke="{stroke}" stroke-width="1.3"/>'
            )
        else:
            cx = lx + 9
            extra = f' stroke="{stroke}" stroke-width="1.6"' if kind == "limit" else ""
            p.append(
                f'<path d="M{cx},{ly - 9} L{cx + 8},{ly - 1} L{cx},{ly + 7} L{cx - 8},{ly - 1} z" fill="{fill}"{extra}/>'
            )
        p.append(text(lx + 26, ly + 3, name, 13))
        lx += 26 + len(name) * 7.3 + 22
    foot = [
        "Other limits: still-checking lines at 15 s and 30 s of a question; your answer spoken within 3 s",
        "(target); if the agent says it's checking but never asks, the server asks you after 5 s; max call",
        "15 min (DC-15). No reply in time: take a matching backup, or end as Needs follow-up.",
        "There is no Web Push yet: the question shows only in an open tab.",
    ]
    p.append(labels(20, ly + 34, foot, size=12.5))
    h = int(ly + 34 + 17 * len(foot) + 10)
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{"".join(p)}</svg>'


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: make_figures.py OUT_DIR")
    OUT = Path(sys.argv[1])
    OUT.mkdir(parents=True, exist_ok=True)
    for name, svg in (
        ("tech-doc-fe-be-communication", fe_be()),
        ("tech-doc-call-timeline", timeline()),
    ):
        (OUT / f"{name}.html").write_text(PAGE.format(font=FONT, svg=svg), encoding="utf-8")
        print("wrote", name)
