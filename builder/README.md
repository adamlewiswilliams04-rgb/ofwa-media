# Trial reel builder

Runs by itself every day through `.github/workflows/daily-reels.yml` (GitHub Actions). No Claude session, voice credits or paid tools needed.

- `daily.py` tops up to 18 new reels per Dubai day, sets the posting caps, drops queue entries older than 8 days (must stay longer than the 6 to 7 day wait in the queue).
- `build.py --count N` builds N reels now. `--dry DIR` renders without queueing.
- To force a run: put the number of reels wanted at the start of `builder/run_now.txt` (plus any note, e.g. the date) and push.
- `data/places.json` is the pool, in posting order. Every place has a published area (Wikidata) within 1.5% of its mapped OpenStreetMap boundary. `used.json` records what has been built.
- `voice/` holds 24 reusable clips in the George voice.
- Never re-add old items to the queue: the poster only compares against the latest 100 Instagram posts.
- To extend the pool when fewer than 100 places are unused: `cd builder/pool_tools && pip install requests pyproj && MINPOP=40000 python3 wd.py && python3 geo.py && python3 pool.py`, then commit `builder/data/places.json` only. Names in `used.json` are skipped automatically.

## Second format: Dubai over your city

- `daily.py` builds half of each day's 18 with `overlay.py` and half with `build.py`, and alternates them in the queue. If one format fails or runs out, the other fills the day. Overlay reels are named `c0001` and up.
- `overlay.py --count N` builds the next N unused routes and queues them. `--dry DIR [--only Leeds]` renders to DIR without touching the queue.
- `data/overlay_pool.json` holds the routes, every place with coordinates and a Wikidata link. `pool_tools/overlay_pool.py` makes it. The names in `BAN` and `DROP` were removed by hand: read the whole list again after any change, the automatic picks once included a red light district and a former camp.
- `data/overlay.json` holds the Dubai places and the first three cities. Distances are computed from coordinates and the build stops if a place is not really on the line.
- Satellite scenes are picked at build time (clear days only) and saved with the route in `overlay_used.json`.
- GitHub Pages allows 1 GB for the whole site. `SITE_MB` in `daily.py` stops new overlay reels before that and the old format fills in.
- `added.json` holds each reel's queue date, not always its build date. When reels are added in bulk, date the waiting ones in posting order, 18 a day, ending about 6 days before the last one posts: too old and it is deleted before it posts, too new and it could repost.
