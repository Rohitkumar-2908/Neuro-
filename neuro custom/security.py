"""
security.py — the app's security pipeline, in one place so it's easy to
audit. Four independent layers, each doing one job:

1. Security headers (`_set_security_headers`) — stop this app's pages from
   being framed by another site (clickjacking), stop MIME-sniffing, and
   lock camera permission on embedded frames to same-origin only.
2. CSRF protection (`_csrf_protect`) — every state-changing request must
   carry a per-session token the page itself issued, so a malicious site
   can't submit an authenticated request on a logged-in user's behalf.
3. Origin/Referer check — defense in depth alongside CSRF: state-changing
   requests whose Origin/Referer doesn't match this server are rejected
   outright, before the CSRF check even runs.
4. Rate limiting (`rate_limit` decorator) — a small in-memory sliding
   window per (IP, route), enough to blunt casual abuse of the chat/log
   endpoints. NOTE: in-memory means per-process; a multi-worker production
   deployment needs a shared store (Redis, etc.) instead — call that out
   explicitly rather than pretending this scales past one process.
"""

from __future__ import annotations

import functools
import secrets
import threading
import time
from collections import defaultdict, deque
from urllib.parse import urlparse

from flask import abort, g, jsonify, request, session

SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


def init_security(app) -> None:
    app.config.setdefault("SESSION_COOKIE_HTTPONLY", True)
    app.config.setdefault("SESSION_COOKIE_SAMESITE", "Lax")
    # Only force Secure cookies when actually serving over HTTPS — forcing
    # it on plain http://localhost would silently break login there.
    app.config.setdefault("SESSION_COOKIE_SECURE", False)

    app.before_request(_ensure_csrf_token)
    app.before_request(_check_origin)
    app.before_request(_csrf_protect)
    app.after_request(_set_security_headers)


# ---- CSRF ------------------------------------------------------------------

def _ensure_csrf_token() -> None:
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(32)
    g.csrf_token = session["csrf_token"]


def _csrf_protect():
    if request.method in SAFE_METHODS:
        return None
    # Static assets and the login/register POSTs (no session yet to key a
    # token off of on a brand new visitor) are exempt; everything else that
    # mutates state requires a matching token.
    if request.endpoint in {"login", "register", "static"}:
        return None

    sent_token = request.headers.get("X-CSRFToken") or (request.form.get("_csrf_token") if request.form else None)
    expected = session.get("csrf_token")
    if not sent_token or not expected or not secrets.compare_digest(sent_token, expected):
        if request.path.startswith("/api/"):
            return jsonify({"ok": False, "error": "Invalid or missing CSRF token."}), 403
        abort(403)
    return None


# ---- origin / referer check --------------------------------------------------

def _check_origin():
    if request.method in SAFE_METHODS or request.endpoint in {"login", "register", "static"}:
        return None

    origin = request.headers.get("Origin") or request.headers.get("Referer")
    if not origin:
        # Some same-origin fetches omit both headers in certain browser
        # configurations; don't hard-fail on absence alone, just skip.
        return None

    host = urlparse(origin).netloc
    if host and host != request.host:
        if request.path.startswith("/api/"):
            return jsonify({"ok": False, "error": "Cross-origin request blocked."}), 403
        abort(403)
    return None


# ---- security headers ---------------------------------------------------------

def _set_security_headers(response):
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    # Camera is used by this app itself via server-side OpenCV, not the
    # browser — explicitly deny browser-side camera/mic access from any
    # frame, first-party or otherwise, since nothing here needs it.
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; "
        "img-src 'self' data: blob:; "
        "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
        "font-src 'self' https://fonts.gstatic.com; "
        # 'unsafe-inline' is required because templates pass server-rendered
        # data to the page via inline <script> tags (e.g. the exercise/game
        # config JSON) rather than a bundler-generated script — this still
        # blocks any *externally injected* script since script-src only
        # allows 'self' plus the one CDN this app actually loads Three.js
        # from for the 3D mascot/orb.
        "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
        "connect-src 'self' https://cdn.jsdelivr.net; "
        "frame-ancestors 'none'"
    )
    return response


# ---- rate limiting -----------------------------------------------------------

class _RateLimiter:
    def __init__(self) -> None:
        self._hits: dict = defaultdict(deque)
        self._lock = threading.Lock()

    def allow(self, key: str, max_calls: int, period_seconds: float) -> bool:
        now = time.monotonic()
        with self._lock:
            bucket = self._hits[key]
            while bucket and now - bucket[0] > period_seconds:
                bucket.popleft()
            if len(bucket) >= max_calls:
                return False
            bucket.append(now)
            return True


_limiter = _RateLimiter()


def rate_limit(max_calls: int, period_seconds: float):
    """Decorator: @rate_limit(20, 60) allows 20 calls per 60s per (IP, route)."""

    def decorator(view):
        @functools.wraps(view)
        def wrapped(*args, **kwargs):
            key = f"{request.remote_addr}:{request.endpoint}"
            if not _limiter.allow(key, max_calls, period_seconds):
                return jsonify({"ok": False, "error": "Too many requests — please slow down."}), 429
            return view(*args, **kwargs)

        return wrapped

    return decorator


# ---- account lockout (brute-force protection) ---------------------------------

class _LoginLockout:
    """Tracks failed login attempts per username (not IP — someone brute-forcing
    one account from many IPs should still get locked out). After
    MAX_ATTEMPTS failures in a row, the account is locked for LOCKOUT_SECONDS.
    A single successful login clears the counter. In-memory, same
    single-process caveat as the rate limiter above."""

    MAX_ATTEMPTS = 6
    LOCKOUT_SECONDS = 300  # 5 minutes

    def __init__(self) -> None:
        self._failures: dict = defaultdict(list)
        self._locked_until: dict = {}
        self._lock = threading.Lock()

    def is_locked(self, username: str) -> float:
        """Returns seconds remaining locked (0 if not locked)."""
        with self._lock:
            until = self._locked_until.get(username)
            if not until:
                return 0.0
            remaining = until - time.monotonic()
            if remaining <= 0:
                self._locked_until.pop(username, None)
                self._failures.pop(username, None)
                return 0.0
            return remaining

    def record_failure(self, username: str) -> None:
        with self._lock:
            now = time.monotonic()
            attempts = self._failures[username]
            attempts.append(now)
            # Only count recent attempts within the lockout window.
            self._failures[username] = [t for t in attempts if now - t < self.LOCKOUT_SECONDS]
            if len(self._failures[username]) >= self.MAX_ATTEMPTS:
                self._locked_until[username] = now + self.LOCKOUT_SECONDS

    def record_success(self, username: str) -> None:
        with self._lock:
            self._failures.pop(username, None)
            self._locked_until.pop(username, None)


login_lockout = _LoginLockout()
