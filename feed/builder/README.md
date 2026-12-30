# Feed carousel builder

Builds the daily 10:00 Instagram carousels for @offplanwithadam. The posting tasks read `feed/feed_manifest.json`; if no post is loaded for a date, nothing goes out that day. (That is why posts stopped after 23 Dec 2026.)

- `python3 carousel.py status` shows how many days are left and every topic already used.
- `python3 carousel.py preview decks.json OUT` renders and checks. Look at every `OUT/sheet_*.jpg`.
- `python3 carousel.py add decks.json` queues the decks on the next free days. It refuses the whole file if any check fails.
- Needs `pip install playwright pillow` and Chrome (or `playwright install chromium`).

`example.json` shows the format: a list of decks with topic, theme (cream, navy or ink; alternate them), caption, hashtags (exactly 5), sources (2 or more URLs) and slides. Slide types: cover (first), stats, list (up to 4 items), table (up to 5 rows), note, cta (last). `**bold**` works in list and note text. The page numbers, sign-off and Savills contact slide are added automatically.
