# Demo deck

Five slides around a live demo. Edit [deck.md](deck.md) together through normal PRs; the layouts are in [templates/](templates/README.md).

## How to edit

- Change the words in `deck.md`. Each slide starts with a comment naming its layout and header, and ends with speaker notes.
- Keep slides short (about 40 words). The notes carry the story.
- With Claude Code, ask for a deck change and the `demo-deck` skill (`.claude/skills/demo-deck/`) applies these rules. It always asks which template to use before writing a slide.

## The built deck

The designed version lives as a Claude Slides deck (on Coco's account; ask Coco to share the link). Its source is in [designed/](designed/): `deck.json` (slide order, font), `deck.css` (the Further Study look: stone, ember, blue gradients, Hanken Grotesk) and one HTML file per slide with speaker notes in `<aside>`. When you change words in `deck.md`, change the matching slide in `designed/slides/` too, or ask Claude to sync them.

## How to build it in Gamma instead

1. Open the **Further Study** template in Gamma and choose *Use template*.
2. Paste `deck.md`. Each `---` becomes a card.
3. Match each card to the layout named in its comment (see `templates/layouts/`), then delete the comment.
4. Move each `> **Notes:**` block into that card's speaker notes.

## Open: the name

The deck says `[NAME]` until we pick. Candidates so far:

| Name | Why |
| --- | --- |
| Hang Tight | What the agent says while it pings you |
| HoldOn | Holds the line, "hold on, quick question" |
| Holo | hold + hello |
| Ollo | Sounds like "hello"; the OO reads like an open line |
| Lino | From "line": keeps it open |
| Paza | From "pause", our edge |
| Kallo | From "call" |
| Tali | From "talk": it talks so you don't have to |
| Becko | From "beckon": calls you in when it needs you |
| Pingo | ping + go |

Add yours to the table. Once we pick, replace every `[NAME]` in `deck.md` in one PR.
