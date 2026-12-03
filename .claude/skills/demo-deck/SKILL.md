---
name: demo-deck
description: Build or edit the demo-day slide deck in slides/deck.md using the layouts in slides/templates. Use whenever someone asks to make, write, change, shorten or restyle the deck, a slide, the pitch, or the demo slides, even if they don't say "deck".
---

# Demo deck

The deck supports a live demo. The demo is the show; slides only set it up and close it. The deck is **7 slides** (the demo itself happens in the app, not on a slide). Add a slide only if someone asks.

Source of truth: `slides/deck.md` (Markdown, one slide per `---` block). Layouts: `slides/templates/README.md` and the images in `slides/templates/layouts/`. The designed deck is a Claude Slides deck whose source is in `slides/designed/` (`deck.css` holds the Further Study look; one HTML file per slide). Keep `deck.md` and `slides/designed/slides/` saying the same words. Gamma with the **Further Study** template is the fallback: paste `deck.md`.

## Always ask for templates first

Before writing or changing any slide:

1. Check `slides/templates/layouts/` for new images and read `slides/templates/README.md`.
2. Show the user the slide plan as a short table (slide, job, proposed layout file) and **ask which template they want for each slide**. Offer your pick first, plus one alternative. Never choose a layout silently, even for a one-slide edit.
3. Only write once they've confirmed. If they add a template, add a row to the templates README.

## The deck's shape

| # | Job | Layout |
| --- | --- | --- |
| 1 | Cover: name, one-line promise, team | `01-cover` |
| 2 | Problem: why a phone call still hurts, and how other AI callers fail | `19-claim-with-list` |
| 3 | Competitors: what each does when stuck, and who asks mid-call | comparison table (no template match) |
| 4 | How it works: the pause-and-ping loop from the user's side | `16-timeline` |
| 5 | Under the hood: the services behind one call and the pause loop | `09-diagram-plate` |
| 6 | Can you trust it: AI mistakes caught in testing and how each was fixed, for a non-tech audience | `13-big-stat-with-image` (hero number, rows instead of the photo) |
| 7 | What's next: three numbered next steps and where to try it | `20-next-steps` |

## Content rules

Modelled on the CallGuard hack1984 deck (cocoleunghokei.github.io/CallGuard/hack1984/deck-public): little text on the slide, the script carries the words.

- **Kicker + claim.** Every slide after the cover has a small caps section label (the running header) and a headline that is a claim, not a topic. "Pause, don't hang up." not "Solution".
- **Word budget.** At most ~40 words on a slide, excluding the header, unless the layout's text budget in the templates README allows more (the timeline allows 5 x 12). If it doesn't fit, cut, don't shrink.
- **Graphic to text.** At least 3 of the 5 slides carry a visual: a diagram, a product screenshot, or one big number. No slide is only bullets.
- **Diagrams.** Show the real mechanism: numbered steps on a line, left to right, one short label each, with the one decision point called out ("Unsure? → ping you"). Use arrows (→) and real UI text (the actual ping wording), not abstract boxes.
- **Speaker notes carry the story.** 60 to 120 words per slide, written to be said aloud. The demo slide's notes are a cue sheet: who drives, the exact scenario, what to click, and the backup if the live call fails.
- **Facts come from the repo.** Pull claims from `docs/requirements.md`, `docs/PRD.md` and `docs/status.md`. Never invent numbers, users or quotes. If a slide wants a number we don't have, leave `TODO(owner)`.
- **Name.** The product is **Voca**. The team on the cover is Coco, Harper, Steve and Lotto.

## Slide block format

```markdown
<!-- slide 3 · layout: 16-timeline · header: HOW IT WORKS -->
# Headline that is a claim

On-slide text (within budget)

> **Notes:** What the speaker says.
```

The HTML comment and the `> **Notes:**` block are for us. When pasting into Gamma, move each Notes block into that card's speaker notes.

## Before you finish

- Count words per slide and confirm each is within budget.
- Confirm every slide's layout was chosen by the user.
- Commit on a branch with a `docs: ...` title and open a PR (see AGENTS.md).
- For every new slide in `slides/designed/`, add its id to `order` and a two-to-three-word topic label to `navLabels` in `deck.json` (for example "Competitors", "Q&A: Trade-offs"; never the headline). The build fails without the label. See "Adding a slide to the web page" in `slides/README.md`.
- Rebuild the shared web page with `python3 slides/build_page.py OUT.html` and offer to publish it to `deck/index.html` on the `gh-pages` branch (see `slides/README.md`).
