# Deck templates

The look comes from the Gamma template **Further Study**. Each image in `layouts/` is one slide layout from it, cropped to the slide. Pick layouts by file name (`01-cover`, `16-timeline`, ...) in `slides/deck.md`.

Add a new template by dropping a cropped screenshot into `layouts/` with the next number and a short name, then adding a row below. Only commit the cropped slide, never a full-screen screenshot (it shows your browser tabs and bookmarks). Raw `Screenshot*.png` files in this folder are git-ignored for that reason.

## Visual character

- Warm stone paper (`#D9D2C7`-ish) for reading slides.
- Soft cool-blue to ember-orange gradient washes on the cover, image plates, quotes and the close.
- Near-black ground with a warm glow at each act break.
- One light grotesque typeface: large caps on the cover and dividers, ember-colored headings on reading slides.
- A running header on every slide after the cover: deck name on the left, section label on the right (`THE PROBLEM`, `HOW IT WORKS`, `DEMO`).
- At most one ornament per slide: a blurred oversized numeral, or one small geometric mark.

## Layouts

| File | Use it for | Text budget |
| --- | --- | --- |
| `01-cover` | Title slide: name in big caps bottom left, two short credit lines bottom right | Name + 2 lines |
| `02-intro-statement` | One big ember sentence plus a short paragraph | ~60 words |
| `03-contents` | Agenda with Part I / II / III | 3 lines |
| `04-act-divider-dark` | Section break on dark ground; title in caps, part label and one quote on the right | Title + 1 quote |
| `05-part-opener-numeral` | Blurred big numeral with two text columns | ~80 words |
| `06-image-plate-title` | Big title over a gradient illustration, one caption line | Title + 1 line |
| `07-quote` | Large pull quote with name, role and headshot | 1 quote |
| `08-statement-big-numeral` | Ember headline, two paragraphs, blurred number at the edge | ~90 words |
| `09-diagram-plate` | Title + subtitle over a simple dot / line diagram | Title + 1 line |
| `10-act-divider-dark-alt` | Second act break (same as 04) | Title + 1 quote |
| `11-colophon` | Closing credits on a gradient | ~50 words |
| `12-stat-row` | Four big numbers in a row with one-line labels | 4 x 8 words |
| `13-big-stat-with-image` | One hero number, two lines of context, a photo on the right | ~45 words |
| `14-bar-chart` | Horizontal bar chart with a takeaway on the left | ~40 words |
| `15-line-chart` | Two-line chart with legend and takeaway on the right | ~40 words |
| `16-timeline` | Five steps on a horizontal line, alternating above and below | 5 x 12 words |
| `17-team` | Four photos with name, role, one line each | 4 x 15 words |
| `18-icon-grid` | Six icons in a 3 x 2 grid with a title and one line each | 6 x 12 words |
| `19-claim-with-list` | A claim on the left, three ruled points on the right | ~70 words |
| `20-next-steps` | Three numbered columns (01 02 03) and a contact line | 3 x 15 words |
