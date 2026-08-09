"""
app.py — Neuro-Pulse AI, Flask edition.

Pure-Python backend: routing, sessions/auth, SQLite persistence, the daily
plan generator, and the Pulse Buddy chatbot all live here and in the
sibling modules (db.py, catalog.py, plans.py, chatbot.py). The only
JavaScript in this project runs the webcam + pose-tracking loop in
static/js/ — that's a hard browser requirement, not a design choice
(Python cannot access a user's camera from inside their browser).
"""

from __future__ import annotations

import functools
import os
import random
from datetime import date

from flask import Flask, Response, abort, g, jsonify, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

import db
from catalog import (
    ADULT_EXERCISES,
    KIDS_GAMES,
    KID_ENCOURAGEMENT_LINES,
    MOTIVATIONAL_LINES,
    STEM_PUZZLES,
    get_adult_exercise,
    get_kid_game,
    get_stem_puzzle,
)
from chatbot import pulse_buddy, coach_bot
from plans import get_adult_daily_plan, get_kids_daily_plan
import biomechanics
import charts
import stem_content
import health_screening
import security
import api_docs as api_docs_module
from camera_worker import camera_worker

app = Flask(__name__)
# In production, set NEUROPULSE_SECRET_KEY in the environment — the fallback
# here is fine for local/dev use only.
app.config["SECRET_KEY"] = os.environ.get("NEUROPULSE_SECRET_KEY", "dev-secret-change-me-in-production")
security.init_security(app)

AVATAR_COLORS = ["#A855F7", "#10B981", "#FB7185", "#38BDF8", "#F59E0B", "#EC4899"]


def login_required(view):
    @functools.wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)

    return wrapped


def current_user():
    user_id = session.get("user_id")
    if not user_id:
        return None
    return db.get_user_by_id(user_id)


@app.context_processor
def inject_user():
    return {"current_user": current_user(), "csrf_token": getattr(g, "csrf_token", session.get("csrf_token", ""))}


# ---- auth -------------------------------------------------------------------

@app.route("/")
def index():
    if session.get("user_id"):
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
@security.rate_limit(10, 60)
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip().lower()
        password = request.form.get("password", "")

        locked_seconds = security.login_lockout.is_locked(username)
        if locked_seconds > 0:
            minutes = max(1, round(locked_seconds / 60))
            return render_template(
                "login.html",
                error=f"Too many failed attempts. Try again in about {minutes} minute(s).",
                username=username,
            )

        user = db.get_user_by_username(username)
        if user is None or not check_password_hash(user["password_hash"], password):
            security.login_lockout.record_failure(username)
            return render_template("login.html", error="Incorrect username or password.", username=username)

        security.login_lockout.record_success(username)
        session["user_id"] = user["id"]
        next_url = request.args.get("next") or url_for("dashboard")
        return redirect(next_url)
    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
@security.rate_limit(6, 60)
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip().lower()
        password = request.form.get("password", "")
        display_name = request.form.get("display_name", "").strip() or username
        profile_type = request.form.get("profile_type", "adult")
        if profile_type not in ("kid", "adult"):
            profile_type = "adult"

        if not username or not password:
            return render_template("register.html", error="Username and password are required.")
        if db.get_user_by_username(username):
            return render_template("register.html", error="That username is already taken.")

        avatar_color = random.choice(AVATAR_COLORS)
        user_id = db.create_user(username, generate_password_hash(password), display_name, profile_type, avatar_color)
        session["user_id"] = user_id
        return redirect(url_for("dashboard"))
    return render_template("register.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ---- dashboard ----------------------------------------------------------------

@app.route("/dashboard")
@login_required
def dashboard():
    user = current_user()
    totals = db.get_totals(user["id"])
    streak = db.get_streak_days(user["id"])
    recent = db.get_recent_activity(user["id"], limit=6)
    level = totals["total_xp"] // 100 + 1

    kids_plan = get_kids_daily_plan()
    adult_plan = get_adult_daily_plan()
    done_today = db.get_today_plan_completion(user["id"])
    last_activity = db.get_last_activity(user["id"])
    health_conditions = db.get_health_conditions(user["id"])

    return render_template(
        "dashboard.html",
        totals=totals,
        streak=streak,
        recent=recent,
        level=level,
        kids_games=KIDS_GAMES,
        adult_exercises=ADULT_EXERCISES,
        kids_plan=kids_plan,
        adult_plan=adult_plan,
        done_today=done_today,
        motivational_line=random.choice(MOTIVATIONAL_LINES),
        last_activity=last_activity,
        health_conditions_count=len(health_conditions),
    )


# ---- kids section ---------------------------------------------------------------

@app.route("/kids")
@login_required
def kids_home():
    return render_template("kids/home.html", games=KIDS_GAMES)


@app.route("/kids/play/<game_id>")
@login_required
def kids_play(game_id):
    game = get_kid_game(game_id)
    if not game:
        abort(404)
    user = current_user()
    db.update_last_activity(user["id"], "kids_game", game["id"], game["name"])
    warnings = health_screening.get_warnings_for_activity(db.get_health_conditions(user["id"]), game["id"])
    return render_template(
        "kids/play.html",
        game=game,
        encouragement=KID_ENCOURAGEMENT_LINES,
        health_warnings=warnings,
        health_disclaimer=health_screening.GENERAL_DISCLAIMER,
    )


@app.route("/kids/plan")
@login_required
def kids_plan():
    user = current_user()
    plan = get_kids_daily_plan()
    done_today = db.get_today_plan_completion(user["id"])
    return render_template("kids/plan.html", plan=plan, done_today=done_today)


@app.route("/kids/buddy")
@login_required
def kids_buddy():
    user = current_user()
    history = db.get_chat_history(user["id"])
    return render_template("kids/buddy.html", history=history)


# ---- kinesthetic STEM puzzles ---------------------------------------------------

@app.route("/kids/stem")
@login_required
def stem_home():
    return render_template("kids/stem_home.html", puzzles=STEM_PUZZLES)


@app.route("/kids/stem/play/<puzzle_id>")
@login_required
def stem_play(puzzle_id):
    puzzle = get_stem_puzzle(puzzle_id)
    if not puzzle:
        abort(404)
    user = current_user()
    db.update_last_activity(user["id"], "stem_puzzle", puzzle["id"], puzzle["name"])

    if puzzle["mechanic"] == "move-select":
        if puzzle["subject"] == "math":
            problem = stem_content.generate_math_problem()
        elif puzzle["subject"] == "science":
            problem = stem_content.generate_science_problem(puzzle.get("topic", ""))
        else:
            problem = stem_content.generate_agriculture_problem(puzzle.get("topic", ""))
        session[f"stem_answer_{puzzle_id}"] = problem["correct_index"]
        move_problem = {"question": problem["question"], "choices": problem["choices"]}
        return render_template("kids/stem_play.html", puzzle=puzzle, move_problem=move_problem, chem_puzzle=None)

    chem = stem_content.get_chemistry_puzzle(puzzle["chem_id"])
    if not chem:
        abort(404)
    return render_template("kids/stem_play.html", puzzle=puzzle, move_problem=None, chem_puzzle=chem)


@app.route("/api/stem/verify", methods=["POST"])
@login_required
def api_stem_verify():
    data = request.get_json(force=True, silent=True) or {}
    puzzle_id = str(data.get("puzzle_id", ""))
    puzzle = get_stem_puzzle(puzzle_id)
    if not puzzle:
        return jsonify({"ok": False, "error": "Unknown puzzle"}), 404

    user = current_user()
    correct = False
    detail = {}

    if puzzle["mechanic"] == "move-select":
        selected_index = data.get("selected_index")
        correct_index = session.get(f"stem_answer_{puzzle_id}")
        correct = correct_index is not None and selected_index == correct_index
    else:
        reactant_coeffs = [int(c) for c in data.get("reactant_coeffs", [])]
        product_coeffs = [int(c) for c in data.get("product_coeffs", [])]
        result = stem_content.check_balance(puzzle["chem_id"], reactant_coeffs, product_coeffs)
        correct = bool(result.get("balanced"))
        detail = result

    if correct:
        db.log_activity(
            user_id=user["id"],
            activity_id=puzzle["id"],
            activity_name=puzzle["name"],
            category="stem_puzzle",
            reps=1,
            duration_seconds=int(data.get("duration_seconds", 0) or 0),
            xp_earned=puzzle.get("xp_per_solve", 20),
            accuracy=100,
        )

    return jsonify({"ok": True, "correct": correct, "detail": detail})


# ---- adult section ------------------------------------------------------------

@app.route("/adult")
@login_required
def adult_home():
    return render_template("adult/home.html", exercises=ADULT_EXERCISES)


@app.route("/adult/exercise/<exercise_id>")
@login_required
def adult_exercise(exercise_id):
    exercise = get_adult_exercise(exercise_id)
    if not exercise:
        abort(404)
    user = current_user()
    db.update_last_activity(user["id"], "adult_exercise", exercise["id"], exercise["name"])
    warnings = health_screening.get_warnings_for_activity(db.get_health_conditions(user["id"]), exercise["id"])
    return render_template(
        "adult/exercise.html",
        exercise=exercise,
        motivational_lines=MOTIVATIONAL_LINES,
        health_warnings=warnings,
        health_disclaimer=health_screening.GENERAL_DISCLAIMER,
    )


@app.route("/adult/plan")
@login_required
def adult_plan():
    user = current_user()
    plan = get_adult_daily_plan()
    done_today = db.get_today_plan_completion(user["id"])
    return render_template("adult/plan.html", plan=plan, done_today=done_today)


# ---- JSON APIs (called by the vanilla-JS pose engine) --------------------------

@app.route("/api/log-activity", methods=["POST"])
@login_required
@security.rate_limit(30, 60)
def api_log_activity():
    data = request.get_json(force=True, silent=True) or {}
    user = current_user()
    category = data.get("category") if data.get("category") in ("kids_game", "adult_exercise", "stem_puzzle") else "kids_game"
    activity_id = str(data.get("activity_id", "unknown"))
    accuracy = int(data.get("accuracy", 0) or 0)

    db.log_activity(
        user_id=user["id"],
        activity_id=activity_id,
        activity_name=str(data.get("activity_name", "Activity")),
        category=category,
        reps=int(data.get("reps", 0) or 0),
        duration_seconds=int(data.get("duration_seconds", 0) or 0),
        xp_earned=int(data.get("xp_earned", 0) or 0),
        accuracy=accuracy,
    )

    # Biomechanics fields are optional — the JS session tracker only sends
    # them when it actually measured something (e.g. no reaction_ms outside
    # Star Catcher / Bubble Jump). Anything present gets logged for growth
    # trend + injury-risk + talent analysis.
    bio_fields = ("knee_min_angle", "symmetry_avg", "reaction_ms_avg", "jump_explosion_avg", "hip_alignment_avg")
    if any(data.get(f) is not None for f in bio_fields):
        db.log_biomechanics(
            user_id=user["id"],
            activity_id=activity_id,
            category=category if category != "stem_puzzle" else "kids_game",
            knee_min_angle=data.get("knee_min_angle"),
            symmetry_score=data.get("symmetry_avg"),
            reaction_ms=data.get("reaction_ms_avg"),
            jump_explosion_index=data.get("jump_explosion_avg"),
            hip_alignment_score=data.get("hip_alignment_avg"),
            accuracy=accuracy,
        )

    totals = db.get_totals(user["id"])
    return jsonify({"ok": True, "total_xp": totals["total_xp"], "level": totals["total_xp"] // 100 + 1})


# ---- growth & health (biomechanics analytics) ------------------------------------

@app.route("/growth")
@login_required
def growth():
    user = current_user()
    summary = biomechanics.get_growth_summary(user["id"])

    charts_by_metric = {}
    for key, info in summary.items():
        values = [p.value for p in info["points"]]
        charts_by_metric[key] = charts.sparkline_svg(values, color=_metric_color(key))

    risk_flags = biomechanics.assess_injury_risk(user["id"])
    talent_flags = biomechanics.assess_talent_flags(user["id"])
    recent = db.get_recent_biomechanics(user["id"], limit=8)

    return render_template(
        "growth.html",
        summary=summary,
        charts_by_metric=charts_by_metric,
        risk_flags=risk_flags,
        talent_flags=talent_flags,
        recent=recent,
        has_any_data=bool(summary),
    )


def _metric_color(key: str) -> str:
    return {
        "reaction_ms": "#38BDF8",
        "jump_explosion_index": "#A855F7",
        "symmetry_score": "#10B981",
        "accuracy": "#F59E0B",
        "hip_alignment_score": "#FB7185",
    }.get(key, "#10B981")


@app.route("/api/plan/toggle", methods=["POST"])
@login_required
def api_plan_toggle():
    data = request.get_json(force=True, silent=True) or {}
    user = current_user()
    item_id = str(data.get("item_id", ""))
    done = bool(data.get("done", False))
    if not item_id:
        return jsonify({"ok": False, "error": "item_id required"}), 400
    if done:
        db.mark_plan_item_done(user["id"], item_id)
    else:
        db.unmark_plan_item(user["id"], item_id)
    return jsonify({"ok": True})


@app.route("/api/chat", methods=["POST"])
@login_required
@security.rate_limit(20, 60)
def api_chat():
    data = request.get_json(force=True, silent=True) or {}
    message = str(data.get("message", ""))[:500]
    user = current_user()
    db.save_chat_message(user["id"], "user", message)
    bot = pulse_buddy if user["profile_type"] == "kid" else coach_bot
    reply = bot.reply(message)
    db.save_chat_message(user["id"], "buddy", reply)
    return jsonify({"reply": reply})


# ---- AI assistant (video-call style, camera optional) ----------------------------

@app.route("/assistant")
@login_required
def assistant():
    user = current_user()
    is_kid = user["profile_type"] == "kid"
    return render_template(
        "assistant.html",
        is_kid=is_kid,
        assistant_name="Pulse Buddy" if is_kid else "Your Neuro-Pulse Coach",
    )


# ---- my data (transparency, export, deletion) -----------------------------------

@app.route("/my-data")
@login_required
def my_data():
    user = current_user()
    return render_template(
        "my_data.html",
        activity_history=db.get_full_activity_history(user["id"]),
        biomechanics_history=db.get_full_biomechanics_history(user["id"]),
        chat_history=db.get_full_chat_history(user["id"]),
        totals=db.get_totals(user["id"]),
        streak=db.get_streak_days(user["id"]),
    )


@app.route("/api/my-data/export")
@login_required
def api_my_data_export():
    user = current_user()
    payload = {
        "account": {
            "username": user["username"],
            "display_name": user["display_name"],
            "profile_type": user["profile_type"],
            "created_at": user["created_at"],
        },
        "health_conditions": sorted(db.get_health_conditions(user["id"])),
        "activity_history": [dict(r) for r in db.get_full_activity_history(user["id"])],
        "biomechanics_history": [dict(r) for r in db.get_full_biomechanics_history(user["id"])],
        "chat_history": [dict(r) for r in db.get_full_chat_history(user["id"])],
    }
    response = jsonify(payload)
    response.headers["Content-Disposition"] = f"attachment; filename=neuropulse-data-{user['username']}.json"
    return response


@app.route("/api/my-data/delete", methods=["POST"])
@login_required
@security.rate_limit(3, 300)
def api_my_data_delete():
    data = request.get_json(force=True, silent=True) or {}
    user = current_user()
    if not check_password_hash(user["password_hash"], str(data.get("password", ""))):
        return jsonify({"ok": False, "error": "Incorrect password."}), 403
    db.delete_user_account(user["id"])
    session.clear()
    return jsonify({"ok": True})


# ---- health profile ------------------------------------------------------------

@app.route("/health-profile", methods=["GET", "POST"])
@login_required
def health_profile():
    user = current_user()
    if request.method == "POST":
        selected = request.form.getlist("conditions")
        valid_ids = {c["id"] for c in health_screening.CONDITIONS}
        db.set_health_conditions(user["id"], [c for c in selected if c in valid_ids])
        return redirect(url_for("health_profile", saved=1))

    return render_template(
        "health_profile.html",
        conditions=health_screening.CONDITIONS,
        selected=db.get_health_conditions(user["id"]),
        disclaimer=health_screening.GENERAL_DISCLAIMER,
        saved=request.args.get("saved") == "1",
    )


# ---- server-side camera (OpenCV + MediaPipe) -----------------------------------

@app.route("/video_feed")
@login_required
def video_feed():
    return Response(camera_worker.mjpeg_stream(), mimetype="multipart/x-mixed-replace; boundary=frame")


@app.route("/api/camera/start", methods=["POST"])
@login_required
@security.rate_limit(10, 30)
def api_camera_start():
    snapshot = camera_worker.acquire()
    return jsonify(snapshot.to_json())


@app.route("/api/camera/stop", methods=["POST"])
@login_required
def api_camera_stop():
    camera_worker.release()
    return jsonify({"ok": True})


@app.route("/api/pose-data")
@login_required
def api_pose_data():
    return jsonify(camera_worker.snapshot().to_json())


# ---- theme -----------------------------------------------------------------------

@app.route("/api/theme/toggle", methods=["POST"])
@login_required
def api_theme_toggle():
    user = current_user()
    new_scheme = "dark" if user["color_scheme"] == "light" else "light"
    db.set_color_scheme(user["id"], new_scheme)
    return jsonify({"ok": True, "color_scheme": new_scheme})


# ---- API docs ----------------------------------------------------------------------

@app.route("/api/docs")
def api_docs():
    return render_template("api_docs.html", routes=api_docs_module.build_route_table(app))


if __name__ == "__main__":
    db.init_db()
    app.run(debug=True, host="0.0.0.0", port=5000)
