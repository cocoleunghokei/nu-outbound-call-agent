"""Build the designed deck into one standalone web page.

Reads slides/designed (deck.json, deck.css, slides/<id>.html) and writes a single HTML file
with a small viewer: arrow keys or click to move, N for speaker notes, F for full screen.

    python3 slides/build_page.py out/deck/index.html

The page is what the team opens at cocoleunghokei.github.io/nu-outbound-call-agent/deck/.
"""

import html
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent / "designed"

VIEWER_CSS = """
html, body { margin: 0; height: 100%; background: #1c1816; overflow: hidden; }
#stage { position: absolute; left: 50%; top: 50%; width: 1920px; height: 1080px;
  transform-origin: 0 0; }
section { position: absolute; inset: 0; width: 1920px; height: 1080px; overflow: hidden;
  }
section:not(.on) { display: none !important; }
:where(section > :not(.bg)) { position: relative; }
section aside { display: none; }
h1, h2, h3, p { margin: 0; }
table { border-collapse: collapse; text-align: left; }
hr { margin: 0; border: 0; align-self: stretch; }
x-connector { display: block; position: relative; border-top: 2px solid currentColor;
  margin: 0 8px; }
x-connector[head="end"]::after { content: ""; position: absolute; right: -2px; top: -8px;
  border: 7px solid transparent; border-left: 12px solid currentColor; border-right: 0; }
#bar { position: fixed; left: 0; right: 0; bottom: 0; display: flex; gap: 16px;
  align-items: center; justify-content: center; padding: 10px 16px;
  font: 14px 'Hanken Grotesk', Arial, sans-serif; color: #F4EEE6;
  background: rgba(28, 24, 22, 0.85); }
#bar button { font: inherit; color: inherit; background: none;
  border: 1px solid rgba(244, 238, 230, 0.4); border-radius: 6px; padding: 4px 12px;
  cursor: pointer; }
#notes { position: fixed; left: 0; right: 0; bottom: 46px; max-height: 40vh; overflow: auto;
  display: none; padding: 16px 24px; white-space: pre-wrap;
  font: 17px/1.5 'Hanken Grotesk', Arial, sans-serif; color: #F4EEE6;
  background: rgba(28, 24, 22, 0.94); }
body.notes #notes { display: block; }
"""

VIEWER_JS = """
const slides = [...document.querySelectorAll('#stage > section')];
const stage = document.getElementById('stage');
const count = document.getElementById('count');
const notes = document.getElementById('notes');
let i = Math.max(0, Math.min(slides.length - 1, (parseInt(location.hash.slice(1)) || 1) - 1));
function fit() {
  const s = Math.min(innerWidth / 1920, (innerHeight - 46) / 1080);
  stage.style.transform = `scale(${s}) translate(-50%, -50%)`;
  stage.style.marginTop = '-23px';
}
function show(n) {
  i = Math.max(0, Math.min(slides.length - 1, n));
  slides.forEach((el, k) => el.classList.toggle('on', k === i));
  count.textContent = `${i + 1} / ${slides.length}`;
  const aside = slides[i].querySelector('aside');
  notes.textContent = aside ? aside.textContent.trim() : '';
  history.replaceState(null, '', '#' + (i + 1));
}
document.getElementById('nav-prev').onclick = () => show(i - 1);
document.getElementById('nav-next').onclick = () => show(i + 1);
document.getElementById('nav-notes').onclick = () => document.body.classList.toggle('notes');
stage.onclick = () => show(i + 1);
addEventListener('keydown', e => {
  if (['ArrowRight', 'PageDown', ' '].includes(e.key)) { e.preventDefault(); show(i + 1); }
  if (['ArrowLeft', 'PageUp'].includes(e.key)) show(i - 1);
  if (e.key === 'n' || e.key === 'N') document.body.classList.toggle('notes');
  if (e.key === 'f' || e.key === 'F') {
    document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen();
  }
});
addEventListener('resize', fit);
fit(); show(i);
"""


# Element ids the viewer looks up. A slide with one of these ids would capture the lookup and
# break that control (slide "next" once stole the → button's click handler).
VIEWER_IDS = frozenset({"stage", "notes", "bar", "count", "nav-prev", "nav-next", "nav-notes"})


def build() -> str:
    """Return the standalone deck page; refuse slide ids that clash with the viewer's own."""
    deck = json.loads((HERE / "deck.json").read_text(encoding="utf-8"))
    clashes = sorted(VIEWER_IDS.intersection(deck["order"]))
    if clashes:
        raise SystemExit(f"slide ids clash with the viewer's element ids: {', '.join(clashes)}")
    css = (HERE / "deck.css").read_text(encoding="utf-8")
    fonts = "".join(
        f'<link rel="stylesheet" href="{html.escape(face["href"])}">\n'
        for face in deck.get("faces", {}).values()
    )
    sections = "\n".join(
        (HERE / "slides" / f"{sid}.html").read_text(encoding="utf-8") for sid in deck["order"]
    )
    title = html.escape(deck.get("title", "Deck"))
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
{fonts}<style>{css}{VIEWER_CSS}</style>
</head>
<body>
<div id="stage">
{sections}
</div>
<div id="notes"></div>
<div id="bar"><button id="nav-prev" aria-label="Previous slide">←</button><span id="count"></span><button id="nav-next" aria-label="Next slide">→</button><button id="nav-notes">Notes (N)</button><span>F: full screen</span></div>
<script>{VIEWER_JS}</script>
</body>
</html>
"""


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: python3 slides/build_page.py OUT.html", file=sys.stderr)
        return 2
    out = Path(argv[1])
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build(), encoding="utf-8")
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
