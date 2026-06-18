# CLAUDE.md

Guidance for Claude Code working in this repo.

## What this is

`post-tracker`: local single-user app to track posting cooldowns per
community/destination and know when each is ready to post again. Not a scheduler
— it publishes nothing, only tracks timers. Full spec in `README.md` (Spanish).

Status: built. As of 2026-06-17 `server.py` and `index.html` exist and implement
the spec below. `README.md` is the original spec (Spanish); where this file and
the README disagree, this file reflects current behavior.

## Hard constraints (do not violate)

- **Backend: Python 3 stdlib only.** No Flask/FastAPI, no `pip install`. Use
  `http.server` + `json`. Must run via `python3 server.py` on Linux/macOS with
  nothing installed.
- **Frontend: a single `index.html`, vanilla JS.** No React/Vue, no build step,
  no npm, no bundler. CSS inline or a separate `style.css`.
- **Persistence: one JSON file.** No SQLite, no ORM, no DB.
- **No auth, no multi-user, no locks.** Single writer (the server).

If something seems to need a dependency or framework, it is out of scope — see
README "No-objetivos".

## Architecture

Two files (keep it that way; if `server.py` grows too big, split storage into
`store.py` — no package structure):

```
server.py     # http.server + REST API + JSON storage (all backend)
index.html    # full UI (HTML + CSS + vanilla JS)
```

- Data file: `data.json` next to `server.py`, override with env
  `POST_TRACKER_DATA`. **Atomic writes**: write `.tmp` then `os.replace`.
- Port: default `8765`, override with `--port` or env `PORT`.

## Data model & state logic

Item fields: `id`, `name` (optional), `url`, `cooldown` (seconds), `last_post`
(epoch UTC, null if never), `history` (list of epoch UTC).

- All times **epoch UTC internally**; local-time conversion is display-only, in
  the client.
- **State is derived, never persisted.** On `GET /api/items` compute per item:
  - `ready` = `last_post is None` or `now >= last_post + cooldown`
  - `ready_at` = `last_post + cooldown` (null if never posted)
  - `remaining` = `max(0, ready_at - now)` (client recounts against `ready_at`)

## API

JSON everywhere; errors use correct HTTP status + `{"error": "..."}`.
`cooldown` is always in **seconds**.

- `GET /` → serve `index.html`
- `GET /api/items` → list with derived fields
- `POST /api/items` → create `{name?, url, cooldown}`
- `PUT /api/items/{id}` → partial edit `{name?, url?, cooldown?}` (must NOT touch `last_post`)
- `DELETE /api/items/{id}`
- `POST /api/items/{id}/posted` → `last_post = now`, push to history (starts cooldown)
- `POST /api/items/{id}/unpost` → reset to ready: `last_post = null`, pop trailing history entry

`server.py` also normalizes URLs without a scheme (prepends `https://`) on create,
edit, and read — otherwise the browser resolves them relative to the app origin
(localhost).

## Conventions

- Direct, concise code; no speculative abstraction.
- Validate input server-side (url non-empty, cooldown > 0).
- JSON writes always atomic.
- UI: minimalist, rounded cards, system font stack, no UI libs. **Dark mode only**,
  corporate **Slate/Azul** palette (bg `#0f172a`, card `#1e293b`, accent `#3b82f6`,
  ready green `#22c55e`). Buttons are box-style with inline SVG icons (no emoji).
- **Fixed card order** (creation order) — do NOT sort by state; cards must not jump
  when their status changes.
- Live countdown via `setInterval` recalculated from `ready_at`. Status pill:
  green "Listo para postear" when ready, else "Postear en: <counter>".
- Per card, the primary button is a **state toggle** driven by the live countdown:
  ready → blue "Posteado" (click = `posted`, starts timer); in cooldown →
  neutral "No posteado" (click = `unpost`, clears timer). Other actions: Editar,
  Eliminar — all three buttons in one row.

## Run

```sh
python3 server.py            # http://localhost:8765
python3 server.py --port 9000
python3 server.py --no-browser
python3 server.py --verbose      # log every HTTP request (debug); quiet by default
```

Per-request logs are off by default (clean output for end users); `--verbose`
re-enables them via `Handler.verbose`.

Single-instance guard: if the port is already in use, `main()` assumes an
instance is running, opens the browser, and exits 0 (no crash, no double start).

End-user launchers (see `INSTALL.md`):
- `Post-Tracker.command` — Mac double-click (Finder runs it in Terminal).
- `start.sh` — shared launcher (Mac + Linux); checks for `python3`, runs the
  server in the foreground so closing the window / Ctrl-C stops it.
- Linux double-click is intentionally not supported; users run `./start.sh` from
  a terminal.
