"""
backend/utils/scheduler_tasks.py – Background scheduled jobs
"""
from datetime import date, timedelta


def check_overdue_books(app):
    """Mark overdue transactions and update fines. Runs daily at 1 AM."""
    with app.app_context():
        try:
            from backend.app import db
            from backend.models.book import Transaction, Notification
            from backend.models.user import User

            fine_rate = float(app.config['FINE_PER_DAY'])
            overdue = Transaction.query.filter(
                Transaction.status.in_(['issued', 'renewed']),
                Transaction.due_date < date.today()
            ).all()

            for tx in overdue:
                fine = tx.calc_fine(fine_rate)
                old_fine = float(tx.fine_amount or 0)
                tx.status      = 'overdue'
                tx.fine_amount = fine

                # Update user fine balance (increment by new fine amount)
                if fine > old_fine:
                    diff = fine - old_fine
                    tx.user.fine_balance = float(tx.user.fine_balance or 0) + diff

                # Send overdue email (once when first goes overdue)
                if old_fine == 0 and fine > 0:
                    notif = Notification(
                        user_id = tx.user_id,
                        type    = 'overdue',
                        title   = 'Book Overdue',
                        message = f'"{tx.book.title}" is {tx.days_overdue()} day(s) overdue. Fine: ₹{fine:.2f}'
                    )
                    db.session.add(notif)
                    try:
                        from backend.utils.email_service import send_overdue_email
                        send_overdue_email(tx.user, tx.book, tx)
                    except Exception:
                        pass

            db.session.commit()
            app.logger.info(f"[SCHEDULER] Overdue check: {len(overdue)} records updated.")
        except Exception as e:
            app.logger.error(f"[SCHEDULER] check_overdue_books error: {e}")


def send_due_reminders(app):
    """Send reminder emails for books due soon. Runs daily at 8 AM."""
    with app.app_context():
        try:
            from backend.app import db
            from backend.models.book import Transaction, Notification

            reminder_days = int(app.config['REMINDER_DAYS'])
            remind_date   = date.today() + timedelta(days=reminder_days)

            txs = Transaction.query.filter(
                Transaction.status.in_(['issued', 'renewed']),
                Transaction.due_date == remind_date
            ).all()

            for tx in txs:
                notif = Notification(
                    user_id = tx.user_id,
                    type    = 'due_reminder',
                    title   = 'Due Date Reminder',
                    message = f'"{tx.book.title}" is due on {tx.due_date.strftime("%d %b %Y")} ({reminder_days} days left).'
                )
                db.session.add(notif)
                try:
                    from backend.utils.email_service import send_due_reminder_email
                    send_due_reminder_email(tx.user, tx.book, tx, reminder_days)
                except Exception:
                    pass

            db.session.commit()
            app.logger.info(f"[SCHEDULER] Reminders sent: {len(txs)}")
        except Exception as e:
            app.logger.error(f"[SCHEDULER] send_due_reminders error: {e}")


def expire_reservations(app):
    """Cancel expired reservations. Runs daily at 12:30 AM."""
    with app.app_context():
        try:
            from backend.app import db
            from backend.models.book import Reservation
            from datetime import datetime

            expired = Reservation.query.filter(
                Reservation.status == 'ready',
                Reservation.expires_at < datetime.utcnow()
            ).all()

            for r in expired:
                r.status = 'cancelled'
                # Return copy to availability
                r.book.available_copies += 1

            db.session.commit()
            app.logger.info(f"[SCHEDULER] Expired {len(expired)} reservations.")
        except Exception as e:
            app.logger.error(f"[SCHEDULER] expire_reservations error: {e}")
