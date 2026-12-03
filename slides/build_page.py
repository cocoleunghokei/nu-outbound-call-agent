"""Build the designed deck into one standalone web page.

Reads slides/designed (deck.json, deck.css, slides/<id>.html) and writes a single HTML file
with a small viewer: arrow keys or click to move, N for speaker notes, F for full screen,
S to open or close the slide list on the left.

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
#nav { position: fixed; left: 0; top: 0; bottom: 46px; width: 260px; box-sizing: border-box;
  display: flex; flex-direction: column; font: 14px 'Hanken Grotesk', Arial, sans-serif;
  color: #F4EEE6; background: rgba(28, 24, 22, 0.96);
  border-right: 1px solid rgba(244, 238, 230, 0.12); transition: transform 200ms ease; }
body.nav-closed #nav { transform: translateX(-100%); }
#nav-head { display: flex; align-items: center; justify-content: space-between;
  padding: 14px 12px 10px 18px; font-size: 12px; letter-spacing: 1px; text-transform: uppercase;
  color: rgba(244, 238, 230, 0.6); }
#nav-list { flex: 1; overflow-y: auto; margin: 0; padding: 0 8px 12px; list-style: none; }
#nav-list li.group-head { padding: 14px 10px 6px; font-size: 11px; letter-spacing: 1px;
  text-transform: uppercase; color: rgba(244, 238, 230, 0.5); }
#nav-list li.group-head + li { margin-top: 0; }
#nav-list li.group-head:not(:first-child) { margin-top: 10px;
  border-top: 1px solid rgba(244, 238, 230, 0.14); }
#nav-list button { display: flex; gap: 12px; width: 100%; padding: 8px 10px; border: 0;
  border-radius: 6px; font: inherit; line-height: 1.3; text-align: left; color: inherit;
  background: none; cursor: pointer; opacity: 0.72; }
#nav-list button:hover { background: rgba(244, 238, 230, 0.08); opacity: 1; }
#nav-list button[aria-current="true"] { background: rgba(217, 103, 63, 0.28); opacity: 1; }
#nav-list .num { flex: none; width: 20px; color: #E3A587; font-variant-numeric: tabular-nums; }
.nav-icon { font: 16px 'Hanken Grotesk', Arial, sans-serif; color: #F4EEE6; background: none;
  border: 1px solid rgba(244, 238, 230, 0.3); border-radius: 6px; padding: 2px 8px;
  cursor: pointer; }
#nav-open { position: fixed; left: 10px; top: 10px; display: none;
  background: rgba(28, 24, 22, 0.85); }
body.nav-closed #nav-open { display: block; }
body.nav-open #notes { left: 260px; }
"""

VIEWER_JS = """
const slides = [...document.querySelectorAll('#stage > section')];
const stage = document.getElementById('stage');
const count = document.getElementById('count');
const notes = document.getElementById('notes');
const navList = document.getElementById('nav-list');
const NAV_W = 260;
const navItems = slides.map((el, k) => {
  const head = el.querySelector('.hdr-r, .title, .cover-name, h1, h2');
  const label = (el.dataset.nav || (head ? head.textContent : el.id)).trim().replace(/\\s+/g, ' ');
  if (el.dataset.group) {
    const head = document.createElement('li');
    head.className = 'group-head';
    head.textContent = el.dataset.group;
    navList.appendChild(head);
  }
  const li = document.createElement('li');
  const b = document.createElement('button');
  b.type = 'button';
  b.innerHTML = '<span class="num"></span><span class="label"></span>';
  b.querySelector('.num').textContent = k + 1;
  b.querySelector('.label').textContent = label;
  b.onclick = () => show(k);
  li.appendChild(b);
  navList.appendChild(li);
  return b;
});
function navOpen() { return document.body.classList.contains('nav-open'); }
function setNav(open) {
  document.body.classList.toggle('nav-open', open);
  document.body.classList.toggle('nav-closed', !open);
  try { localStorage.setItem('deck-nav', open ? 'open' : 'closed'); } catch (e) {}
  fit();
}
let i = Math.max(0, Math.min(slides.length - 1, (parseInt(location.hash.slice(1)) || 1) - 1));
function fit() {
  const left = navOpen() && innerWidth > 720 ? NAV_W : 0;
  const s = Math.min((innerWidth - left) / 1920, (innerHeight - 46) / 1080);
  stage.style.left = `${left + (innerWidth - left) / 2}px`;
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
  navItems.forEach((b, k) => b.setAttribute('aria-current', k === i ? 'true' : 'false'));
  navItems[i].scrollIntoView({ block: 'nearest' });
}
document.getElementById('nav-prev').onclick = () => show(i - 1);
document.getElementById('nav-next').onclick = () => show(i + 1);
document.getElementById('nav-notes').onclick = () => document.body.classList.toggle('notes');
document.getElementById('nav-slides').onclick = () => setNav(!navOpen());
document.getElementById('nav-close').onclick = () => setNav(false);
document.getElementById('nav-open').onclick = () => setNav(true);
stage.onclick = () => show(i + 1);
addEventListener('keydown', e => {
  if (['ArrowRight', 'PageDown', ' '].includes(e.key)) { e.preventDefault(); show(i + 1); }
  if (['ArrowLeft', 'PageUp'].includes(e.key)) show(i - 1);
  if (e.key === 'n' || e.key === 'N') document.body.classList.toggle('notes');
  if (e.key === 's' || e.key === 'S') setNav(!navOpen());
  if (e.key === 'f' || e.key === 'F') {
    document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen();
  }
});
addEventListener('resize', fit);
let saved = null;
try { saved = localStorage.getItem('deck-nav'); } catch (e) {}
setNav(saved ? saved === 'open' : innerWidth > 720);
show(i);
"""


# Element ids the viewer looks up. A slide with one of these ids would capture the lookup and
# break that control (slide "next" once stole the → button's click handler).
VIEWER_IDS = frozenset(
    {
        "stage",
        "notes",
        "bar",
        "count",
        "nav",
        "nav-head",
        "nav-list",
        "nav-open",
        "nav-close",
        "nav-slides",
        "nav-prev",
        "nav-next",
        "nav-notes",
    }
)


def _tag_section(section_html: str, *, group: str | None, nav_label: str | None) -> str:
    """Add viewer attributes to a slide's opening <section>.

    ``data-group`` names the slide-list group this slide starts (deck.json ``navGroups``, such
    as "Talk" or "Appendix"); ``data-nav`` is its short name in that list (``navLabels``).
    """
    attrs = ""
    if group:
        attrs += f'data-group="{html.escape(group)}" '
    if nav_label:
        attrs += f'data-nav="{html.escape(nav_label)}" '
    return section_html.replace("<section ", f"<section {attrs}", 1)


def build() -> str:
    """Return the standalone deck page; refuse slide ids that clash with the viewer's own."""
    deck = json.loads((HERE / "deck.json").read_text(encoding="utf-8"))
    clashes = sorted(sid for sid in deck["order"] if sid in VIEWER_IDS or sid.startswith("nav"))
    if clashes:
        raise SystemExit(f"slide ids clash with the viewer's element ids: {', '.join(clashes)}")
    css = (HERE / "deck.css").read_text(encoding="utf-8")
    fonts = "".join(
        f'<link rel="stylesheet" href="{html.escape(face["href"])}">\n'
        for face in deck.get("faces", {}).values()
    )
    groups = deck.get("navGroups", {})
    labels = deck.get("navLabels", {})
    unlabelled = [sid for sid in deck["order"] if not labels.get(sid)]
    if unlabelled:
        raise SystemExit(
            "add a short slide-list label to navLabels in deck.json for: " + ", ".join(unlabelled)
        )
    sections = "\n".join(
        _tag_section(
            (HERE / "slides" / f"{sid}.html").read_text(encoding="utf-8"),
            group=groups.get(sid),
            nav_label=labels.get(sid),
        )
        for sid in deck["order"]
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
<nav id="nav" aria-label="Slides">
<div id="nav-head"><span>Slides</span>
<button id="nav-close" class="nav-icon" aria-label="Collapse slide list">«</button></div>
<ol id="nav-list"></ol>
</nav>
<button id="nav-open" class="nav-icon" aria-label="Open slide list">☰</button>
<div id="bar"><button id="nav-prev" aria-label="Previous slide">←</button>
<span id="count"></span><button id="nav-next" aria-label="Next slide">→</button>
<button id="nav-slides">Slides (S)</button><button id="nav-notes">Notes (N)</button>
<span>F: full screen</span></div>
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
