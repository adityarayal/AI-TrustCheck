"""Main Flask application factory and core routes for AI TrustCheck."""

import json
import os
from functools import wraps
from urllib.parse import urlparse

from flask import (
    Flask,
    flash,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    send_file,
    session,
    url_for,
)
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_wtf.csrf import CSRFError, CSRFProtect
from sqlalchemy import or_
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.security import check_password_hash, generate_password_hash

from config import Config
from models import AnalysisHistory, ChecklistProgress, LearningProgress, User, db
from services.gemini_service import GeminiServiceError, analyze_ai_response
from utils.pdf_export import generate_analysis_pdf
from utils.helpers import (
    BIAS_QUIZ_QUESTIONS,
    BIAS_SCENARIOS,
    CHECKLIST_ITEM_IDS,
    CHECKLIST_ITEMS,
    PRIVACY_CARDS,
    PRIVACY_QUIZ_QUESTIONS,
    RESPONSIBLE_AI_PRINCIPLES,
    SAMPLE_ANALYZER_PROMPT,
    SAMPLE_ANALYZER_RESPONSE,
    count_total_issues,
    get_daily_tip,
    is_valid_email,
    normalize_email,
    safe_truncate,
)

csrf = CSRFProtect()
limiter = Limiter(key_func=get_remote_address, default_limits=[])


def create_app(config_object=Config) -> Flask:
    """Create and configure the Flask application instance."""
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_object)

    # Ensure instance folder exists for the SQLite database (outside static/)
    os.makedirs(app.instance_path, exist_ok=True)

    db.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)

    with app.app_context():
        db.create_all()

    @app.before_request
    def load_current_user():
        """Load the authenticated user from session for the current request."""
        g.current_user = None
        user_id = session.get("user_id")
        if user_id is not None:
            user = db.session.get(User, user_id)
            if user is None:
                session.clear()
            else:
                g.current_user = user

    @app.context_processor
    def inject_template_globals():
        """Make current_user and endpoint helper available in all Jinja templates."""
        return {
            "current_user": getattr(g, "current_user", None),
            "has_endpoint": lambda name: name in app.view_functions,
        }

    @app.after_request
    def apply_security_headers(response):
        """Set baseline HTTP security headers on every response."""
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self';",
        )
        return response

    def login_required(view_func):
        """Protect routes so only authenticated users can access them."""

        @wraps(view_func)
        def wrapped(*args, **kwargs):
            if g.current_user is None:
                if request.path.startswith("/api/"):
                    return jsonify({"error": "Authentication required."}), 401
                flash("Please sign in to access AI TrustCheck.", "warning")
                return redirect(url_for("login", next=request.path))
            return view_func(*args, **kwargs)

        return wrapped

    def _is_safe_next_url(target: str | None) -> bool:
        """Allow redirects only to local relative paths."""
        if not target:
            return False
        parsed = urlparse(target)
        return not parsed.scheme and not parsed.netloc and target.startswith("/")

    # ------------------------------------------------------------------
    # Authentication Routes
    # ------------------------------------------------------------------

    @app.route("/")
    def index():
        if g.current_user is not None:
            return redirect(url_for("dashboard"))
        return redirect(url_for("login"))

    @app.route("/login", methods=["GET", "POST"])
    @limiter.limit("10 per minute", methods=["POST"])
    def login():
        if g.current_user is not None:
            return redirect(url_for("dashboard"))

        email = ""
        if request.method == "POST":
            email = normalize_email(request.form.get("email", ""))
            password = request.form.get("password", "")

            if not email or not password:
                flash("Please enter both your email address and password.", "danger")
                return render_template("login.html", email=email), 400

            user = User.query.filter_by(email=email).first()
            if user is None or not check_password_hash(user.password_hash, password):
                # Generic error avoids confirming whether an email address is registered
                flash("Invalid email address or password.", "danger")
                return render_template("login.html", email=email), 401

            session.clear()
            session.permanent = True
            session["user_id"] = user.id
            flash(f"Welcome back, {user.name}!", "success")

            next_url = request.args.get("next")
            if _is_safe_next_url(next_url):
                return redirect(next_url)
            return redirect(url_for("dashboard"))

        return render_template("login.html", email=email)

    @app.route("/signup", methods=["GET", "POST"])
    @limiter.limit("10 per minute", methods=["POST"])
    def signup():
        if g.current_user is not None:
            return redirect(url_for("dashboard"))

        name = ""
        email = ""
        if request.method == "POST":
            name = " ".join(request.form.get("name", "").split())
            email = normalize_email(request.form.get("email", ""))
            password = request.form.get("password", "")
            confirm_password = request.form.get("confirm_password", "")

            errors = []
            if len(name) < 2 or len(name) > 120:
                errors.append("Full name must be between 2 and 120 characters.")
            if not is_valid_email(email):
                errors.append("Please enter a valid email address.")
            if len(password) < 8 or len(password) > 128:
                errors.append("Password must be between 8 and 128 characters.")
            if password != confirm_password:
                errors.append("Passwords do not match.")

            if errors:
                for err in errors:
                    flash(err, "danger")
                return render_template("signup.html", name=name, email=email), 400

            if User.query.filter_by(email=email).first() is not None:
                flash("An account with that email address already exists.", "warning")
                return render_template("signup.html", name=name, email=email), 409

            try:
                user = User(
                    name=name,
                    email=email,
                    password_hash=generate_password_hash(password),
                )
                db.session.add(user)
                db.session.commit()
            except SQLAlchemyError:
                db.session.rollback()
                flash("Could not create your account right now. Please try again.", "danger")
                return render_template("signup.html", name=name, email=email), 500

            flash("Account created successfully. Please sign in.", "success")
            return redirect(url_for("login"))

        return render_template("signup.html", name=name, email=email)

    @app.route("/logout", methods=["POST"])
    @login_required
    def logout():
        session.clear()
        flash("You have been signed out safely.", "info")
        return redirect(url_for("login"))

    # ------------------------------------------------------------------
    # Dashboard Route
    # ------------------------------------------------------------------

    @app.route("/dashboard")
    @login_required
    def dashboard():
        user = g.current_user
        total_analyses = AnalysisHistory.query.filter_by(user_id=user.id).count()
        total_issues = (
            db.session.query(db.func.coalesce(db.func.sum(AnalysisHistory.issues_count), 0))
            .filter(AnalysisHistory.user_id == user.id)
            .scalar()
        )
        recent_analyses = (
            AnalysisHistory.query.filter_by(user_id=user.id)
            .order_by(AnalysisHistory.created_at.desc())
            .limit(5)
            .all()
        )

        checklist_record = ChecklistProgress.query.filter_by(user_id=user.id).first()
        completed_items = checklist_record.get_items() if checklist_record else []
        checklist_total = len(CHECKLIST_ITEMS)
        checklist_pct = round((len(completed_items) / checklist_total) * 100) if checklist_total else 0

        completed_modules = LearningProgress.query.filter_by(
            user_id=user.id, completed=True
        ).count()
        learning_total = 3  # Bias Quiz, Privacy Quiz, Verification Checklist
        learning_pct = round((min(completed_modules, learning_total) / learning_total) * 100)

        recent_cards = [
            {
                "id": item.id,
                "created_at": item.created_at,
                "preview": safe_truncate(item.ai_response, 110),
                "overall_assessment": item.overall_assessment,
                "issues_count": item.issues_count,
                "analysis_mode": item.analysis_mode,
            }
            for item in recent_analyses
        ]

        return render_template(
            "dashboard.html",
            total_analyses=total_analyses,
            total_issues=int(total_issues or 0),
            checklist_done=len(completed_items),
            checklist_total=checklist_total,
            checklist_pct=checklist_pct,
            learning_done=min(completed_modules, learning_total),
            learning_total=learning_total,
            learning_pct=learning_pct,
            recent_analyses=recent_cards,
            daily_tip=get_daily_tip(),
        )

    # ------------------------------------------------------------------
    # AI Response Analyzer Routes
    # ------------------------------------------------------------------

    @app.route("/analyzer")
    @login_required
    def analyzer():
        gemini_configured = bool(app.config.get("GEMINI_API_KEY", "").strip())
        return render_template(
            "analyzer.html",
            gemini_configured=gemini_configured,
            gemini_model=app.config.get("GEMINI_MODEL", "gemini-2.5-flash"),
            min_response_chars=app.config.get("ANALYZER_MIN_RESPONSE_CHARS", 20),
            max_response_chars=app.config.get("ANALYZER_MAX_RESPONSE_CHARS", 5000),
            max_prompt_chars=app.config.get("ANALYZER_MAX_PROMPT_CHARS", 1000),
            sample_prompt=SAMPLE_ANALYZER_PROMPT,
            sample_response=SAMPLE_ANALYZER_RESPONSE,
        )

    @app.route("/api/analyze", methods=["POST"])
    @login_required
    @limiter.limit("15 per minute")
    def api_analyze():
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return jsonify({"error": "Invalid JSON request body."}), 400

        raw_prompt = payload.get("original_prompt", "")
        raw_response = payload.get("ai_response", "")
        if not isinstance(raw_prompt, str) or not isinstance(raw_response, str):
            return jsonify({"error": "Prompt and response must be plain text strings."}), 400

        original_prompt = raw_prompt.strip()
        ai_response = raw_response.strip()

        min_chars = app.config.get("ANALYZER_MIN_RESPONSE_CHARS", 20)
        max_chars = app.config.get("ANALYZER_MAX_RESPONSE_CHARS", 5000)
        max_prompt_chars = app.config.get("ANALYZER_MAX_PROMPT_CHARS", 1000)

        if len(ai_response) < min_chars:
            return jsonify(
                {"error": f"Please enter at least {min_chars} characters in the AI response field."}
            ), 400
        if len(ai_response) > max_chars:
            return jsonify(
                {"error": f"AI response exceeds the maximum limit of {max_chars} characters."}
            ), 400
        if len(original_prompt) > max_prompt_chars:
            return jsonify(
                {"error": f"Original prompt exceeds the maximum limit of {max_prompt_chars} characters."}
            ), 400

        try:
            analysis, mode = analyze_ai_response(
                ai_response=ai_response,
                original_prompt=original_prompt,
                api_key=app.config.get("GEMINI_API_KEY", ""),
                model_name=app.config.get("GEMINI_MODEL", "gemini-2.5-flash"),
                timeout_seconds=app.config.get("GEMINI_TIMEOUT_SECONDS", 25),
            )
        except GeminiServiceError as exc:
            return jsonify({"error": exc.user_message}), exc.status_code

        issues_count = count_total_issues(analysis)
        try:
            record = AnalysisHistory(
                user_id=g.current_user.id,
                original_prompt=original_prompt or None,
                ai_response=ai_response,
                analysis_result=json.dumps(analysis),
                overall_assessment=analysis.get("overall_assessment", "Needs verification"),
                issues_count=issues_count,
                analysis_mode=mode,
            )
            db.session.add(record)
            db.session.commit()
        except SQLAlchemyError:
            db.session.rollback()
            return jsonify({"error": "Analysis completed, but saving to history failed."}), 500

        return jsonify(
            {
                "analysis_id": record.id,
                "analysis_mode": mode,
                "issues_count": issues_count,
                "analysis": analysis,
                "detail_url": url_for("analysis_detail", analysis_id=record.id),
            }
        ), 200

    # ------------------------------------------------------------------
    # Analysis History Routes (Strictly User-Isolated)
    # ------------------------------------------------------------------

    @app.route("/history")
    @login_required
    def history():
        query_text = " ".join(request.args.get("q", "").split())[:120]
        assessment_filter = request.args.get("assessment", "").strip()

        stmt = AnalysisHistory.query.filter_by(user_id=g.current_user.id)
        if query_text:
            like_pattern = f"%{query_text}%"
            stmt = stmt.filter(
                or_(
                    AnalysisHistory.ai_response.ilike(like_pattern),
                    AnalysisHistory.original_prompt.ilike(like_pattern),
                )
            )
        if assessment_filter in {
            "Needs verification",
            "Some claims require verification",
            "No obvious issues detected",
        }:
            stmt = stmt.filter(AnalysisHistory.overall_assessment == assessment_filter)

        records = stmt.order_by(AnalysisHistory.created_at.desc()).all()
        items = [
            {
                "id": rec.id,
                "created_at": rec.created_at,
                "preview": safe_truncate(rec.ai_response, 150),
                "prompt_preview": safe_truncate(rec.original_prompt or "", 90),
                "overall_assessment": rec.overall_assessment,
                "issues_count": rec.issues_count,
                "analysis_mode": rec.analysis_mode,
            }
            for rec in records
        ]
        total_user_records = AnalysisHistory.query.filter_by(user_id=g.current_user.id).count()
        return render_template(
            "history.html",
            items=items,
            total_user_records=total_user_records,
            query_text=query_text,
            assessment_filter=assessment_filter,
        )

    @app.route("/history/<int:analysis_id>")
    @login_required
    def analysis_detail(analysis_id: int):
        record = AnalysisHistory.query.filter_by(
            id=analysis_id, user_id=g.current_user.id
        ).first_or_404()
        analysis = record.parsed_result()
        return render_template(
            "analysis_detail.html",
            record=record,
            analysis=analysis,
        )

    @app.route("/history/<int:analysis_id>/delete", methods=["POST"])
    @login_required
    def delete_analysis(analysis_id: int):
        record = AnalysisHistory.query.filter_by(
            id=analysis_id, user_id=g.current_user.id
        ).first_or_404()
        try:
            db.session.delete(record)
            db.session.commit()
            flash("Analysis record deleted.", "success")
        except SQLAlchemyError:
            db.session.rollback()
            flash("Could not delete that analysis record. Please try again.", "danger")
        return redirect(url_for("history"))

    @app.route("/history/delete-all", methods=["POST"])
    @login_required
    def delete_all_history():
        if request.form.get("confirm_delete") != "yes":
            flash("Please check the confirmation box before deleting all history.", "warning")
            return redirect(url_for("history"))
        try:
            AnalysisHistory.query.filter_by(user_id=g.current_user.id).delete()
            db.session.commit()
            flash("All of your saved analysis history has been deleted.", "success")
        except SQLAlchemyError:
            db.session.rollback()
            flash("Could not clear analysis history right now. Please try again.", "danger")
        return redirect(url_for("history"))

    # ------------------------------------------------------------------
    # Educational Modules & Verification Checklist Routes
    # ------------------------------------------------------------------

    @app.route("/bias-detector")
    @login_required
    def bias_detector():
        quiz_progress = LearningProgress.query.filter_by(
            user_id=g.current_user.id, module_key="bias_quiz"
        ).first()
        return render_template(
            "bias_detector.html",
            scenarios=BIAS_SCENARIOS,
            quiz_questions=BIAS_QUIZ_QUESTIONS,
            quiz_progress=quiz_progress,
        )

    @app.route("/privacy-guide")
    @login_required
    def privacy_guide():
        quiz_progress = LearningProgress.query.filter_by(
            user_id=g.current_user.id, module_key="privacy_quiz"
        ).first()
        return render_template(
            "privacy_guide.html",
            privacy_cards=PRIVACY_CARDS,
            principles=RESPONSIBLE_AI_PRINCIPLES,
            quiz_questions=PRIVACY_QUIZ_QUESTIONS,
            quiz_progress=quiz_progress,
        )

    @app.route("/checklist")
    @login_required
    def checklist():
        record = ChecklistProgress.query.filter_by(user_id=g.current_user.id).first()
        completed_items = record.get_items() if record else []
        completed_items = [item for item in completed_items if item in CHECKLIST_ITEM_IDS]
        total = len(CHECKLIST_ITEMS)
        progress_pct = round((len(completed_items) / total) * 100) if total else 0
        return render_template(
            "checklist.html",
            items=CHECKLIST_ITEMS,
            completed_items=completed_items,
            progress_pct=progress_pct,
        )

    @app.route("/api/checklist", methods=["POST"])
    @login_required
    def api_save_checklist():
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict) or not isinstance(payload.get("completed_items"), list):
            return jsonify({"error": "completed_items must be a list."}), 400

        # Preserve order and keep only recognized checklist IDs
        valid_items = []
        seen = set()
        for raw_id in payload["completed_items"]:
            item_id = str(raw_id)
            if item_id in CHECKLIST_ITEM_IDS and item_id not in seen:
                seen.add(item_id)
                valid_items.append(item_id)

        try:
            record = ChecklistProgress.query.filter_by(user_id=g.current_user.id).first()
            if record is None:
                record = ChecklistProgress(user_id=g.current_user.id)
                db.session.add(record)
            record.set_items(valid_items)

            # Sync checklist completion into LearningProgress
            checklist_done = len(valid_items) == len(CHECKLIST_ITEMS)
            lp = LearningProgress.query.filter_by(
                user_id=g.current_user.id, module_key="checklist_completed"
            ).first()
            if lp is None:
                lp = LearningProgress(
                    user_id=g.current_user.id,
                    module_key="checklist_completed",
                )
                db.session.add(lp)
            lp.completed = checklist_done
            lp.score = len(valid_items)
            lp.total = len(CHECKLIST_ITEMS)

            db.session.commit()
        except SQLAlchemyError:
            db.session.rollback()
            return jsonify({"error": "Could not save checklist progress."}), 500

        total = len(CHECKLIST_ITEMS)
        pct = round((len(valid_items) / total) * 100) if total else 0
        return jsonify(
            {
                "completed_items": valid_items,
                "completed_count": len(valid_items),
                "total": total,
                "progress_pct": pct,
            }
        ), 200

    @app.route("/api/learning-progress", methods=["POST"])
    @login_required
    def api_save_learning_progress():
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return jsonify({"error": "Invalid JSON body."}), 400

        module_key = str(payload.get("module_key", "")).strip()
        if module_key not in {"bias_quiz", "privacy_quiz"}:
            return jsonify({"error": "Unknown learning module."}), 400

        try:
            score = int(payload.get("score", 0))
            total = int(payload.get("total", 0))
        except (TypeError, ValueError):
            return jsonify({"error": "Score and total must be integers."}), 400

        if total <= 0 or score < 0 or score > total:
            return jsonify({"error": "Invalid quiz score values."}), 400

        try:
            lp = LearningProgress.query.filter_by(
                user_id=g.current_user.id, module_key=module_key
            ).first()
            if lp is None:
                lp = LearningProgress(
                    user_id=g.current_user.id,
                    module_key=module_key,
                )
                db.session.add(lp)
            lp.completed = bool(payload.get("completed", True))
            lp.score = score
            lp.total = total
            db.session.commit()
        except SQLAlchemyError:
            db.session.rollback()
            return jsonify({"error": "Could not save learning progress."}), 500

        return jsonify({"module_key": module_key, "completed": lp.completed, "score": score, "total": total}), 200

    # ------------------------------------------------------------------
    # Optional Features: PDF Export, Profile/Settings, Account Deletion
    # ------------------------------------------------------------------

    @app.route("/history/<int:analysis_id>/pdf")
    @login_required
    def export_analysis_pdf(analysis_id: int):
        record = AnalysisHistory.query.filter_by(
            id=analysis_id, user_id=g.current_user.id
        ).first_or_404()
        pdf_buffer = generate_analysis_pdf(record)
        return send_file(
            pdf_buffer,
            mimetype="application/pdf",
            as_attachment=True,
            download_name=f"ai_trustcheck_report_{record.id}.pdf",
        )

    @app.route("/profile", methods=["GET", "POST"])
    @login_required
    def profile():
        user = g.current_user
        if request.method == "POST":
            action = request.form.get("action", "")
            if action == "update_name":
                new_name = " ".join(request.form.get("name", "").split())
                if len(new_name) < 2 or len(new_name) > 120:
                    flash("Full name must be between 2 and 120 characters.", "danger")
                    return render_template("profile.html"), 400
                try:
                    user.name = new_name
                    db.session.commit()
                    flash("Display name updated.", "success")
                except SQLAlchemyError:
                    db.session.rollback()
                    flash("Could not update your name right now.", "danger")
                return redirect(url_for("profile"))

            if action == "update_password":
                current_pw = request.form.get("current_password", "")
                new_pw = request.form.get("new_password", "")
                confirm_pw = request.form.get("confirm_new_password", "")

                if not check_password_hash(user.password_hash, current_pw):
                    flash("Current password is incorrect.", "danger")
                    return render_template("profile.html"), 400
                if len(new_pw) < 8 or len(new_pw) > 128:
                    flash("New password must be between 8 and 128 characters.", "danger")
                    return render_template("profile.html"), 400
                if new_pw != confirm_pw:
                    flash("New passwords do not match.", "danger")
                    return render_template("profile.html"), 400

                try:
                    user.password_hash = generate_password_hash(new_pw)
                    db.session.commit()
                    flash("Password updated successfully.", "success")
                except SQLAlchemyError:
                    db.session.rollback()
                    flash("Could not update password right now.", "danger")
                return redirect(url_for("profile"))

            flash("Unsupported settings action.", "warning")
            return redirect(url_for("profile"))

        return render_template("profile.html")

    @app.route("/profile/delete", methods=["POST"])
    @login_required
    def delete_account():
        user = g.current_user
        password = request.form.get("password", "")
        confirmed = request.form.get("confirm_account_delete") == "yes"

        if not confirmed:
            flash("Please confirm permanent account deletion before continuing.", "warning")
            return redirect(url_for("profile"))
        if not check_password_hash(user.password_hash, password):
            flash("Current password is incorrect. Account was not deleted.", "danger")
            return render_template("profile.html"), 400

        try:
            db.session.delete(user)
            db.session.commit()
        except SQLAlchemyError:
            db.session.rollback()
            flash("Could not delete your account right now. Please try again.", "danger")
            return redirect(url_for("profile"))

        session.clear()
        flash("Your account and associated personal data have been permanently deleted.", "info")
        return redirect(url_for("login"))

    # ------------------------------------------------------------------
    # Error Handlers
    # ------------------------------------------------------------------

    @app.errorhandler(CSRFError)
    def handle_csrf_error(error):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Security token expired or missing. Please refresh and try again."}), 400
        flash("Your form session expired or was invalid. Please try again.", "warning")
        if getattr(g, "current_user", None) is not None:
            return redirect(url_for("dashboard")), 400
        return render_template("login.html", email=""), 400

    @app.errorhandler(413)
    def handle_payload_too_large(error):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Submitted content exceeds the maximum allowed request size."}), 413
        flash("Submitted content is too large.", "danger")
        return redirect(request.referrer or url_for("dashboard"))

    @app.errorhandler(429)
    def handle_rate_limit(error):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Too many requests. Please wait a moment before trying again."}), 429
        flash("Too many attempts. Please wait a minute and try again.", "warning")
        return render_template("login.html", email=""), 429

    @app.errorhandler(404)
    def handle_not_found(error):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Requested resource was not found."}), 404
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def handle_server_error(error):
        db.session.rollback()
        if request.path.startswith("/api/"):
            return jsonify({"error": "An unexpected server error occurred."}), 500
        return render_template("errors/500.html"), 500

    return app


app = create_app()

if __name__ == "__main__":
    debug_enabled = os.getenv("FLASK_DEBUG", "0") == "1"
    app.run(debug=debug_enabled)
