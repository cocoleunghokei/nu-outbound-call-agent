# Demo deck

Seven slides, plus three backup slides (8 to 10) for judges' questions on the pause and the evals; the live demo happens in the app. Edit [deck.md](deck.md) together through normal PRs; the layouts are in [templates/](templates/README.md).

## How to edit

- Change the words in `deck.md`. Each slide starts with a comment naming its layout and header, and ends with speaker notes.
- Keep slides short (about 40 words). The notes carry the story.
- With Claude Code, ask for a deck change and the `demo-deck` skill (`.claude/skills/demo-deck/`) applies these rules. It always asks which template to use before writing a slide.

## The built deck

**Open it:** https://cocoleunghokei.github.io/nu-outbound-call-agent/deck/ (arrow keys or click to move, N for speaker notes, F for full screen; add `#6` to the address to jump to slide 6).

That page is built from [designed/](designed/) by `python3 slides/build_page.py OUT.html` and lives on the `gh-pages` branch at `deck/index.html`, next to the eval history page. After a deck change merges, rebuild it and commit the file to `deck/` on `gh-pages`.

The designed version lives as a Claude Slides deck (on Coco's account; ask Coco to share the link). Its source is in [designed/](designed/): `deck.json` (slide order, font), `deck.css` (the Further Study look: stone, ember, blue gradients, Hanken Grotesk) and one HTML file per slide with speaker notes in `<aside>`. When you change words in `deck.md`, change the matching slide in `designed/slides/` too, or ask Claude to sync them.

## How to build it in Gamma instead

1. Open the **Further Study** template in Gamma and choose *Use template*.
2. Paste `deck.md`. Each `---` becomes a card.
3. Match each card to the layout named in its comment (see `templates/layouts/`), then delete the comment.
4. Move each `> **Notes:**` block into that card's speaker notes.

## The name: Voca

Picked Nov 30. Short, sounds like *voice*, easy to say on stage. Heads-up: an earlier voice-AI startup for call centers was called Voca.ai (bought by Snap around 2020), so expect a judge to mention it.
