"""
utils/email_service.py - Email notification service using Flask-Mail
"""
from flask import current_app, render_template_string
from flask_mail import Mail, Message
from datetime import date

mail = Mail()


# ─── Email Templates ──────────────────────────────────────────────────────────

DUE_REMINDER_TEMPLATE = """
<html><body style="font-family:Arial,sans-serif;max-width:600px;margin:auto;padding:20px;">
  <div style="background:#1e3a5f;color:white;padding:20px;border-radius:8px 8px 0 0;">
    <h2>📚 {{library_name}} - Due Date Reminder</h2>
  </div>
  <div style="background:#f9f9f9;padding:20px;border:1px solid #ddd;">
    <p>Dear <strong>{{user_name}}</strong>,</p>
    <p>This is a friendly reminder that the following book is due soon:</p>
    <table style="width:100%;border-collapse:collapse;">
      <tr style="background:#1e3a5f;color:white;">
        <th style="padding:10px;text-align:left;">Book</th>
        <th style="padding:10px;text-align:left;">Due Date</th>
        <th style="padding:10px;text-align:left;">Days Left</th>
      </tr>
      <tr style="background:#fff;">
        <td style="padding:10px;border-bottom:1px solid #eee;">{{book_title}} by {{book_author}}</td>
        <td style="padding:10px;border-bottom:1px solid #eee;">{{due_date}}</td>
        <td style="padding:10px;border-bottom:1px solid #eee;color:{{days_color}};">{{days_remaining}} day(s)</td>
      </tr>
    </table>
    <p>Please return or renew the book before the due date to avoid fines.</p>
    <p>Fine: ₹{{fine_per_day}} per day after due date.</p>
    <p>Visit <a href="{{library_url}}">{{library_url}}</a> to manage your books.</p>
  </div>
  <div style="background:#eee;padding:10px;text-align:center;font-size:12px;">
    {{library_name}} | Automated Notification | Do not reply
  </div>
</body></html>
"""

OVERDUE_TEMPLATE = """
<html><body style="font-family:Arial,sans-serif;max-width:600px;margin:auto;padding:20px;">
  <div style="background:#c0392b;color:white;padding:20px;border-radius:8px 8px 0 0;">
    <h2>⚠️ {{library_name}} - Overdue Notice</h2>
  </div>
  <div style="background:#f9f9f9;padding:20px;border:1px solid #ddd;">
    <p>Dear <strong>{{user_name}}</strong>,</p>
    <p>Your book is <strong style="color:#c0392b;">OVERDUE</strong>. Please return it immediately.</p>
    <table style="width:100%;border-collapse:collapse;">
      <tr style="background:#c0392b;color:white;">
        <th style="padding:10px;">Book</th><th style="padding:10px;">Due Date</th>
        <th style="padding:10px;">Days Late</th><th style="padding:10px;">Fine</th>
      </tr>
      <tr style="background:#fff;">
        <td style="padding:10px;">{{book_title}}</td>
        <td style="padding:10px;">{{due_date}}</td>
        <td style="padding:10px;color:#c0392b;">{{days_late}} day(s)</td>
        <td style="padding:10px;color:#c0392b;">₹{{fine_amount}}</td>
      </tr>
    </table>
    <p>Fine increases by ₹{{fine_per_day}} each day. Return as soon as possible.</p>
  </div>
  <div style="background:#eee;padding:10px;text-align:center;font-size:12px;">{{library_name}}</div>
</body></html>
"""

RESERVATION_READY_TEMPLATE = """
<html><body style="font-family:Arial,sans-serif;max-width:600px;margin:auto;padding:20px;">
  <div style="background:#27ae60;color:white;padding:20px;border-radius:8px 8px 0 0;">
    <h2>✅ {{library_name}} - Your Reserved Book is Available!</h2>
  </div>
  <div style="background:#f9f9f9;padding:20px;border:1px solid #ddd;">
    <p>Dear <strong>{{user_name}}</strong>,</p>
    <p>Great news! The book you reserved is now available:</p>
    <p><strong>{{book_title}}</strong> by {{book_author}}</p>
    <p>Please collect it by <strong>{{expiry_date}}</strong>. 
    After this date, the reservation will be cancelled.</p>
    <p>Visit us or log in to confirm pickup.</p>
  </div>
  <div style="background:#eee;padding:10px;text-align:center;font-size:12px;">{{library_name}}</div>
</body></html>
"""

WELCOME_TEMPLATE = """
<html><body style="font-family:Arial,sans-serif;max-width:600px;margin:auto;padding:20px;">
  <div style="background:#1e3a5f;color:white;padding:20px;border-radius:8px 8px 0 0;">
    <h2>📚 Welcome to {{library_name}}!</h2>
  </div>
  <div style="background:#f9f9f9;padding:20px;border:1px solid #ddd;">
    <p>Dear <strong>{{user_name}}</strong>,</p>
    <p>Your account has been created successfully. Here's what you can do:</p>
    <ul>
      <li>🔍 Search and browse thousands of books</li>
      <li>📖 Issue books online (up to {{max_books}} at a time)</li>
      <li>🔔 Get due date reminders by email</li>
      <li>⭐ Rate and review books</li>
      <li>🤖 Ask our AI chatbot for help</li>
    </ul>
    <p>Login at: <a href="{{library_url}}">{{library_url}}</a></p>
  </div>
  <div style="background:#eee;padding:10px;text-align:center;font-size:12px;">{{library_name}}</div>
</body></html>
"""


class EmailService:
    """Handles all email notifications for the library system"""

    def __init__(self, app=None):
        self.app = app

    def _render(self, template, **kwargs):
        """Simple template variable substitution"""
        result = template
        for key, value in kwargs.items():
            result = result.replace('{{' + key + '}}', str(value))
        return result

    def send_due_reminder(self, user, transaction):
        """Send due date reminder email"""
        try:
            days = (transaction.due_date - date.today()).days
            days_color = '#e67e22' if days <= 2 else '#27ae60'
            html = self._render(
                DUE_REMINDER_TEMPLATE,
                library_name=current_app.config.get('LIBRARY_NAME', 'CloudLib'),
                user_name=user.name,
                book_title=transaction.book.title,
                book_author=transaction.book.author,
                due_date=str(transaction.due_date),
                days_remaining=days,
                days_color=days_color,
                fine_per_day=current_app.config.get('FINE_PER_DAY', 5.0),
                library_url=current_app.config.get('LIBRARY_URL', 'http://localhost:5000')
            )
            msg = Message(
                subject=f"📚 Reminder: Book due in {days} day(s) - {transaction.book.title}",
                recipients=[user.email],
                html=html
            )
            mail.send(msg)
            return True
        except Exception as e:
            current_app.logger.error(f"Email send failed: {e}")
            return False

    def send_overdue_notice(self, user, transaction, fine_amount, days_late):
        """Send overdue notice with fine details"""
        try:
            html = self._render(
                OVERDUE_TEMPLATE,
                library_name=current_app.config.get('LIBRARY_NAME', 'CloudLib'),
                user_name=user.name,
                book_title=transaction.book.title,
                due_date=str(transaction.due_date),
                days_late=days_late,
                fine_amount=fine_amount,
                fine_per_day=current_app.config.get('FINE_PER_DAY', 5.0)
            )
            msg = Message(
                subject=f"⚠️ OVERDUE: {transaction.book.title} - Fine: ₹{fine_amount}",
                recipients=[user.email],
                html=html
            )
            mail.send(msg)
            return True
        except Exception as e:
            current_app.logger.error(f"Overdue email failed: {e}")
            return False

    def send_reservation_ready(self, user, reservation):
        """Notify user their reserved book is available"""
        try:
            from datetime import timedelta
            expiry = date.today() + timedelta(days=3)
            html = self._render(
                RESERVATION_READY_TEMPLATE,
                library_name=current_app.config.get('LIBRARY_NAME', 'CloudLib'),
                user_name=user.name,
                book_title=reservation.book.title,
                book_author=reservation.book.author,
                expiry_date=str(expiry)
            )
            msg = Message(
                subject=f"✅ Your reserved book is available: {reservation.book.title}",
                recipients=[user.email],
                html=html
            )
            mail.send(msg)
            return True
        except Exception as e:
            current_app.logger.error(f"Reservation email failed: {e}")
            return False

    def send_welcome(self, user):
        """Send welcome email to new user"""
        try:
            html = self._render(
                WELCOME_TEMPLATE,
                library_name=current_app.config.get('LIBRARY_NAME', 'CloudLib'),
                user_name=user.name,
                max_books=current_app.config.get('MAX_BOOKS_PER_USER', 5),
                library_url=current_app.config.get('LIBRARY_URL', 'http://localhost:5000')
            )
            msg = Message(
                subject=f"Welcome to {current_app.config.get('LIBRARY_NAME', 'CloudLib')}!",
                recipients=[user.email],
                html=html
            )
            mail.send(msg)
            return True
        except Exception as e:
            current_app.logger.error(f"Welcome email failed: {e}")
            return False


email_service = EmailService()
