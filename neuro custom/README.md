# Neuro-Pulse AI — Web Edition (Flask, pure Python backend)

A full webcam-powered movement platform: login, dashboard, kids games,
kinesthetic STEM puzzles (math, chemistry, agriculture), adult exercise
tracking, daily plans, an AI companion chatbot, health-aware exercise
warnings, and biomechanics growth/injury-risk/talent analytics.

**Everything is Python.** Routing, auth, the database, the camera capture
and pose-tracking pipeline, the daily plan generator, the chatbot, STEM
puzzle grading, health warnings, and biomechanics analytics all live in
`.py` files. The camera runs **server-side via OpenCV + MediaPipe**
(`camera_worker.py`) — the browser only displays an MJPEG video stream and
polls a JSON endpoint for landmark data. The handful of `.js` files left
are strictly UI glue (drawing game overlays, playing sounds, sending fetch
requests) — no camera or pose-tracking logic runs in the browser.

## Quick start

```bash
pip install -r requirements.txt
python app.py
```

Open `http://localhost:5000` (or `http://127.0.0.1:5000`). Register an
account (pick Kid or Adult), log in, and go.

Because the camera opens **on the machine running `app.py`**, not in the
visitor's browser, there's no browser permission prompt — the trade-off is
that this only makes sense run locally, or with the server and the person
using it on the same machine. Click "Turn on Camera" on any game/exercise/
puzzle page to start it.

## What's inside

```
app.py                 Flask routes: auth, dashboard, kids/adult/STEM
                        sections, health profile, camera control, theme,
                        API docs, and all JSON APIs
security.py              CSRF protection, rate limiting, and security
                        headers -- see "Security" below
camera_worker.py          OpenCV capture + MediaPipe pose pipeline,
                        MJPEG streaming, thread-safe ref-counted start/stop
health_screening.py        Condition list + per-activity caution notes
                        (diabetes, anemia, heart conditions, pregnancy, etc.)
api_docs.py                Builds the self-documenting /api/docs page
                        straight from Flask's route table
db.py                      SQLite -- users, activity log, plan completion,
                        chat history, biomechanics log, health conditions,
                        daily streak tracking, "last activity" (resume)
catalog.py                  All playable content: 6 kids games, 7 adult
                        exercises, 13 STEM puzzles (1 math, 6 chemistry,
                        6 agriculture)
plans.py                     Daily plan generator (day-of-year rotation)
chatbot.py                    "Pulse Buddy" -- rule-based kid-safe chat
stem_content.py                 Math generator, chemistry equation balancer
                              (generic atom-counting checker), agriculture
                              question bank (crops, disease, soil, pests,
                              seasons, irrigation)
biomechanics.py                  Growth trends, injury-risk flags, talent
                              flags -- rule-based heuristics, not diagnoses
charts.py                         Pure-Python SVG sparkline generator
lib/angles.py                      Joint-angle math shared by camera_worker.py
lib/pose_topology.py                BlazePose skeleton connection list

templates/               Jinja2 pages (server-rendered, not React/TSX)
static/css/theme.css       Light theme (default) + dark theme, switchable;
                          soft eye-friendly palette, not a dark-navy shell
static/js/
  csrf.js                   Injects the CSRF token into every POST fetch
  pose-engine.js             Talks to the server camera: starts/stops it,
                            points an <img> at the MJPEG stream, polls
                            /api/pose-data, hands frames to game scripts
  audio.js                    Synth chimes + speech-synthesis voice coach
  mascot3d.js                  Vanilla Three.js mascot (kids) + energy orb
  kids-games.js                 All 6 kids game mechanics
  adult-exercises.js             Generic rep/hold counter for 7 exercises
  stem-puzzles.js                 Movement -> puzzle input (math/agriculture
                                move-select + chemistry balance-equation)
  chat-widget.js                   Floating Pulse Buddy chat bubble
  login-animation.js                Particle canvas on login/register
```

## Security

Everything here is built into `security.py` and applied via
`security.init_security(app)` -- no separate service, no extra
infrastructure:

- **CSRF protection**: every state-changing request (POST/PUT/DELETE)
  must carry a per-session token, either as an `X-CSRFToken` header (JS
  fetches, via `csrf.js`'s `window.NPFetch` wrapper) or a `_csrf_token`
  hidden field (plain HTML forms). Requests without a valid token get a
  `403`. `/login` and `/register` are exempt (there's no session yet) but
  are rate-limited instead.
- **Rate limiting**: an in-memory sliding-window limiter
  (`security.rate_limit(max_calls, per_seconds)`) is applied to login,
  registration, chat, activity logging, STEM verification, and camera
  start -- enough to blunt brute-force/abuse without adding a Redis
  dependency. For a multi-process production deployment, swap this for a
  shared-store limiter (e.g. `flask-limiter` + Redis).
- **Security headers** on every response: `X-Frame-Options: DENY`,
  `X-Content-Type-Options: nosniff`, `Referrer-Policy`, and a
  `Permissions-Policy` that explicitly blocks browser camera/mic/geolocation
  access -- reinforcing that the camera is server-side only.
- **No CORS headers are ever set**, so by default no other website's
  JavaScript can read responses from this app's API, even if a visitor is
  logged in here in another tab.
- **Session cookies** are `HttpOnly` and `SameSite=Lax`.
- Passwords are hashed with `werkzeug.security` (scrypt-based).
- `SECRET_KEY` reads from the `NEUROPULSE_SECRET_KEY` environment
  variable -- the fallback in `app.py` is for local dev only.

None of this makes the app "un-hackable" -- no rate limiter or CSRF token
does -- but it closes the standard set of holes (session riding, brute
force, clickjacking, cross-origin data theft) a small Flask app like this
would otherwise have wide open.

## Feature tour

**Login & accounts** -- session-based auth, SQLite-backed. Registration
asks "Kid or Adult," which drives theme accent, nav defaults, and whether
the floating chat buddy shows.

**Dashboard** -- XP/level, streak, "continue where you left off" (resumes
your last game/exercise/puzzle exactly), recent activity, today's plan
preview, and links into every section including Health Profile.

**Health & Safety Profile** (`/health-profile`) -- an optional, editable
checklist (diabetes, anemia, heart condition, high blood pressure,
asthma/respiratory, pregnancy, joint/injury, epilepsy). When a flagged
condition is relevant to a specific game or exercise, a caution banner
appears before the camera starts -- informational, never a diagnosis, and
always says so.

**Kids Zone** -- 6 webcam games (Star Catcher, Balloon Pop, Dodge the Blob,
Rainbow Trail, Animal Mimic, Bubble Jump).

**STEM Zone** -- kinesthetic learning across three subjects:
- **Math Jump** -- move left/center/right to the correct answer.
- **6 chemistry balancing puzzles** -- reach to raise coefficients, squat
  to check. Grading is a generic atom-counting balance checker, not a
  hardcoded answer.
- **6 agriculture puzzles** -- crop identification, crop disease
  recognition, soil health, pest control, growing seasons, and irrigation,
  using the same move-select mechanic as Math Jump.

**Fitness Zone** -- 7 exercises (squat, jumping jack, push-up, pull-up,
lunge, lateral raise, plank hold) sharing one joint-angle-driven rep/hold
engine, rotating motivational lines, and a reactive 3D energy orb.

**Daily Plans** -- a rotating checklist for both kids and adults, persisted
per day.

**Pulse Buddy** -- rule-based, kid-safe, always-encouraging chat companion.

**Growth & Health** (`/growth`) -- trend sparklines, injury-risk flags, and
talent flags from logged biomechanical metrics. Explicitly framed as
heuristics, not medical or scouting evaluations.

**API Docs** (`/api/docs`) -- every route Flask knows about, pulled
straight from the app's URL map (method, path, auth requirement, rate
limit, description) -- so "what does the backend actually expose" is
always visible and always accurate, generated from the real routes rather
than hand-maintained docs that drift out of sync.

## Theme

Light theme is the default -- soft off-white background, muted color
accents, not a dark-navy shell. Click the sun/moon icon in the nav to
switch to the dark theme (comfortable slate, not pure black/harsh navy);
the choice is saved per-account via `/api/theme/toggle`.

## Notes & honest limitations

- The camera opens wherever `app.py` runs -- for genuinely separate
  client/server machines, you'd need a client-side capture story again;
  this build optimizes for "the person and the server are the same box."
- Push-up and pull-up detection are angle-based approximations tuned to be
  encouraging, not strict form judges.
- The chatbot and biomechanics/health flags are all intentionally
  conservative and transparent -- see the module docstrings in
  `chatbot.py`, `biomechanics.py`, and `health_screening.py`.
- The in-memory rate limiter resets if the process restarts and doesn't
  share state across multiple worker processes -- fine for `python app.py`,
  not sufficient on its own for a multi-process production deployment.
