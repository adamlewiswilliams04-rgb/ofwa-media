# Trial reel builder

Runs by itself every day through `.github/workflows/daily-reels.yml` (GitHub Actions). No Claude session, voice credits or paid tools needed.

- `daily.py` tops up to 18 new reels per Dubai day, sets the posting caps, drops queue entries older than 8 days (must stay longer than the 6 to 7 day wait in the queue).
- `build.py --count N` builds N reels now. `--dry DIR` renders without queueing.
- To force a run: put the number of reels wanted at the start of `builder/run_now.txt` (plus any note, e.g. the date) and push.
- `data/places.json` is the pool, in posting order. Every place has a published area (Wikidata) within 1.5% of its mapped OpenStreetMap boundary. `used.json` records what has been built.
- `voice/` holds 24 reusable clips in the George voice.
- Never re-add old items to the queue: the poster only compares against the latest 100 Instagram posts.
- To extend the pool when fewer than 100 places are unused: `cd builder/pool_tools && pip install requests pyproj && MINPOP=40000 python3 wd.py && python3 geo.py && python3 pool.py`, then commit `builder/data/places.json` only. Names in `used.json` are skipped automatically.

## Second format: Dubai over your city (samples only, not in the daily run yet)

- `overlay.py --dry DIR [--only london]` renders to DIR. It never touches the queue.
- `data/overlay.json` holds every place with its coordinates and source link, plus the exact satellite scenes used. Distances are computed from those coordinates, and the build stops if a place is not really on the line.
- Needs `pip install numpy cairocffi opencv-python-headless pillow pyproj scipy rasterio sherpa-onnx`. The free voice models (about 500 MB) download once to `~/.cache/ofwa`.
