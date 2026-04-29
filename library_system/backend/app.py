"""
backend/app.py – Flask application factory
"""
import os
from flask import Flask, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager
from flask_mail import Mail
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from dotenv import load_dotenv

load_dotenv()

# ── Extensions (initialised without app) ──────────────────────
db      = SQLAlchemy()
jwt     = JWTManager()
mail    = Mail()
limiter = Limiter(key_func=get_remote_address, default_limits=["200 per day", "60 per hour"])


def create_app(env: str = None) -> Flask:
    """Application factory."""
    from config import config

    app = Flask(__name__,
                template_folder='templates',
                static_folder='static')

    # ── Config ────────────────────────────────────────────────
    env = env or os.environ.get('FLASK_ENV', 'development')
    cfg = config.get(env, config['default'])()
    app.config.from_object(cfg)

    # Ensure upload dir exists
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    # ── Init extensions ───────────────────────────────────────
    db.init_app(app)
    jwt.init_app(app)
    mail.init_app(app)
    CORS(app, resources={r"/api/*": {"origins": "*"}})
    limiter.init_app(app)

    # ── Register Blueprints ───────────────────────────────────
    from backend.routes.auth         import auth_bp
    from backend.routes.books        import books_bp
    from backend.routes.transactions import tx_bp
    from backend.routes.reservations import res_bp
    from backend.routes.admin        import admin_bp
    from backend.routes.chatbot      import chatbot_bp
    from backend.routes.recommendations import rec_bp
    from backend.routes.notifications  import notif_bp
    from backend.routes.requests     import requests_bp      # ✅ NEW

    app.register_blueprint(auth_bp,        url_prefix='/api/auth')
    app.register_blueprint(books_bp,       url_prefix='/api/books')
    app.register_blueprint(tx_bp,          url_prefix='/api/transactions')
    app.register_blueprint(res_bp,         url_prefix='/api/reservations')
    app.register_blueprint(admin_bp,       url_prefix='/api/admin')
    app.register_blueprint(chatbot_bp,     url_prefix='/api/chatbot')
    app.register_blueprint(rec_bp,         url_prefix='/api/recommendations')
    app.register_blueprint(notif_bp,       url_prefix='/api/notifications')
    app.register_blueprint(requests_bp,    url_prefix='/api/requests')   # ✅ NEW

    # ── SPA fallback – serve index.html for frontend routes ───
    @app.route('/', defaults={'path': ''})
    @app.route('/<path:path>')
    def serve_frontend(path):
        frontend_dir = os.path.join(app.root_path, '..', 'frontend')
        if path and os.path.exists(os.path.join(frontend_dir, path)):
            return send_from_directory(frontend_dir, path)
        return send_from_directory(frontend_dir, 'index.html')

    # ── Create tables on first run ────────────────────────────
    with app.app_context():
        db.create_all()
        _seed_admin(app)

    # ── Background scheduler ──────────────────────────────────
    _start_scheduler(app)

    return app


def _seed_admin(app):
    """Create or repair the default admin account."""
    from backend.models.user import User
    from werkzeug.security import generate_password_hash
    with app.app_context():
        admin = User.query.filter_by(email='admin@library.com').first()
        if admin:
            changed = False
            if not admin.check_password('Admin@1234'):
                admin.password_hash = generate_password_hash('Admin@1234')
                changed = True
            if admin.role != 'admin':
                admin.role = 'admin'
                changed = True
            if not admin.is_active:
                admin.is_active = True
                changed = True
            if changed:
                db.session.commit()
                print("[SEED] Default admin repaired: admin@library.com / Admin@1234")
        elif not User.query.filter_by(role='admin').first():
            admin = User(
                name='Library Admin',
                email='admin@library.com',
                password_hash=generate_password_hash('Admin@1234'),
                role='admin',
                is_active=True
            )
            db.session.add(admin)
            db.session.commit()
            print("[SEED] Default admin created: admin@library.com / Admin@1234")


def _start_scheduler(app):
    """Start APScheduler for periodic tasks."""
    try:
        from apscheduler.schedulers.background import BackgroundScheduler
        from backend.utils.scheduler_tasks import (
            check_overdue_books, send_due_reminders, expire_reservations
        )
        scheduler = BackgroundScheduler()
        scheduler.add_job(lambda: check_overdue_books(app),  'cron', hour=1,  minute=0)
        scheduler.add_job(lambda: send_due_reminders(app),   'cron', hour=8,  minute=0)
        scheduler.add_job(lambda: expire_reservations(app),  'cron', hour=0,  minute=30)
        scheduler.start()
        print("[SCHEDULER] Background scheduler started.")
    except Exception as e:
        print(f"[SCHEDULER] Could not start scheduler: {e}")


# ── Entry point ───────────────────────────────────────────────
if __name__ == '__main__':
    application = create_app()
    application.run(host='0.0.0.0', port=5000, debug=True)
