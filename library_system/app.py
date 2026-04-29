"""
app.py - Main Flask Application Entry Point
Cloud-Based Library Management System
"""
import os
from flask import Flask, send_from_directory, jsonify
from flask_login import LoginManager
from flask_cors import CORS
from apscheduler.schedulers.background import BackgroundScheduler

from config import config
from models import db, User
from utils.email_service import mail
from routes.auth import auth_bp
from routes.books import books_bp, transactions_bp
from routes.admin import admin_bp, chatbot_bp, notifications_bp


def create_app(config_name='default'):
    """Application factory pattern"""
    app = Flask(__name__, static_folder='static', template_folder='templates')

    # Load config
    app.config.from_object(config[config_name])

    # Initialize extensions
    db.init_app(app)
    mail.init_app(app)
    CORS(app, supports_credentials=True)

    # Flask-Login setup
    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    @login_manager.unauthorized_handler
    def unauthorized():
        return jsonify({'error': 'Authentication required'}), 401

    # Register blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(books_bp)
    app.register_blueprint(transactions_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(chatbot_bp)
    app.register_blueprint(notifications_bp)

    # Serve frontend
    @app.route('/')
    @app.route('/<path:path>')
    def serve_frontend(path='index.html'):
        if path != 'index.html' and os.path.exists(
                os.path.join(app.static_folder, path)):
            return send_from_directory(app.static_folder, path)
        return send_from_directory(app.template_folder, 'index.html')

    # Health check endpoint
    @app.route('/api/health')
    def health():
        return jsonify({'status': 'ok', 'service': 'CloudLib API'}), 200

    # Error handlers
    @app.errorhandler(404)
    def not_found(e):
        return jsonify({'error': 'Resource not found'}), 404

    @app.errorhandler(500)
    def server_error(e):
        return jsonify({'error': 'Internal server error'}), 500

    # Create tables and upload directory
    with app.app_context():
        db.create_all()
        _create_default_admin(app)
        os.makedirs(app.config.get('UPLOAD_FOLDER', 'static/images/uploads'), exist_ok=True)

    # Background scheduler for automated tasks
    _setup_scheduler(app)

    return app


def _create_default_admin(app):
    """Create or repair the default admin user."""
    from models import User
    admin = User.query.filter_by(email='admin@library.com').first()
    if admin:
        changed = False
        if not admin.check_password('Admin@1234'):
            admin.set_password('Admin@1234')
            changed = True
        if admin.role != 'admin':
            admin.role = 'admin'
            changed = True
        if not admin.is_active:
            admin.is_active = True
            changed = True
        if changed:
            db.session.commit()
            print("Default admin repaired: admin@library.com / Admin@1234")
    elif not User.query.filter_by(role='admin').first():
        admin = User(
            name='Library Admin',
            email='admin@library.com',
            role='admin',
            phone='+91-9876543210'
        )
        admin.set_password('Admin@1234')
        db.session.add(admin)
        db.session.commit()
        print("Default admin created: admin@library.com / Admin@1234")


def _setup_scheduler(app):
    """Setup background tasks for notifications and fine updates"""
    scheduler = BackgroundScheduler()

    def update_overdue_and_notify():
        """Daily task: update overdue status and send reminders"""
        with app.app_context():
            from datetime import date, timedelta
            from models import Transaction, Notification
            from utils.email_service import email_service

            today = date.today()
            fine_per_day = app.config.get('FINE_PER_DAY', 5.0)

            # Update overdue
            overdue_txns = Transaction.query.filter(
                Transaction.status == 'issued',
                Transaction.due_date < today
            ).all()
            for txn in overdue_txns:
                txn.status = 'overdue'
                txn.fine_amount = txn.calculate_fine(fine_per_day)

            # Send due reminders (3 days before)
            reminder_date = today + timedelta(days=3)
            due_soon = Transaction.query.filter(
                Transaction.due_date == reminder_date,
                Transaction.status == 'issued'
            ).all()
            for txn in due_soon:
                # Create notification
                notif = Notification(
                    user_id=txn.user_id,
                    type='due_reminder',
                    title='Book Due in 3 Days',
                    message=f'"{txn.book.title}" is due on {txn.due_date}.'
                )
                db.session.add(notif)
                # Send email
                try:
                    email_service.send_due_reminder(txn.user, txn)
                    notif.sent_email = True
                except Exception as e:
                    app.logger.warning(f"Email failed: {e}")

            # Send overdue emails
            overdue_notif_txns = Transaction.query.filter_by(status='overdue').all()
            for txn in overdue_notif_txns:
                days_late = (today - txn.due_date).days
                fine = txn.calculate_fine(fine_per_day)
                txn.fine_amount = fine
                # Check if we already notified today
                recent = Notification.query.filter_by(
                    user_id=txn.user_id, type='overdue'
                ).filter(
                    Notification.created_at >= today
                ).first()
                if not recent:
                    notif = Notification(
                        user_id=txn.user_id,
                        type='overdue',
                        title='Book Overdue!',
                        message=f'"{txn.book.title}" is {days_late} day(s) overdue. Fine: ₹{fine}.'
                    )
                    db.session.add(notif)
                    try:
                        email_service.send_overdue_notice(txn.user, txn, fine, days_late)
                    except Exception:
                        pass

            db.session.commit()
            app.logger.info("✅ Daily overdue update completed")

    # Run daily at 9 AM
    scheduler.add_job(
        func=update_overdue_and_notify,
        trigger='cron',
        hour=9,
        minute=0,
        id='daily_overdue_update'
    )

    # Also run recurring issues check
    def process_recurring_issues():
        """Weekly/monthly recurring book issues"""
        with app.app_context():
            from datetime import date, timedelta
            from models import RecurringIssue, Transaction
            today = date.today()

            active = RecurringIssue.query.filter_by(is_active=True).all()
            for ri in active:
                if ri.end_date and today > ri.end_date:
                    ri.is_active = False
                    continue
                should_issue = False
                if ri.frequency == 'weekly' and (
                        not ri.last_issued or (today - ri.last_issued).days >= 7):
                    should_issue = True
                elif ri.frequency == 'monthly' and (
                        not ri.last_issued or (today - ri.last_issued).days >= 30):
                    should_issue = True

                if should_issue and ri.book.available_copies > 0:
                    txn = Transaction(
                        user_id=ri.user_id,
                        book_id=ri.book_id,
                        issue_date=today,
                        due_date=today + timedelta(days=app.config.get('ISSUE_DURATION_DAYS', 14))
                    )
                    ri.book.available_copies -= 1
                    ri.last_issued = today
                    db.session.add(txn)
            db.session.commit()

    scheduler.add_job(
        func=process_recurring_issues,
        trigger='cron',
        hour=8,
        minute=0,
        id='recurring_issues'
    )

    try:
        scheduler.start()
    except Exception as e:
        app.logger.warning(f"Scheduler not started: {e}")


# Application entry point
app = create_app(os.environ.get('FLASK_ENV', 'development'))

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
