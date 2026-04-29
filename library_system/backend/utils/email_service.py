"""
backend/utils/email_service.py – Email notification helpers using Flask-Mail
"""
from flask import current_app, render_template_string
from flask_mail import Message
from backend.app import mail


# ─── Email Templates ─────────────────────────────────────────

ISSUE_TEMPLATE = """
<html><body style="font-family:Arial,sans-serif;max-width:600px;margin:auto;">
<div style="background:#1a1a2e;padding:20px;border-radius:8px 8px 0 0;">
  <h2 style="color:#e94560;margin:0;">📚 CloudLib</h2>
</div>
<div style="padding:24px;border:1px solid #ddd;border-top:none;border-radius:0 0 8px 8px;">
  <h3 style="color:#1a1a2e;">Book Issued Successfully</h3>
  <p>Hi <strong>{{name}}</strong>,</p>
  <p>The following book has been issued to your account:</p>
  <table style="width:100%;border-collapse:collapse;margin:16px 0;">
    <tr style="background:#f8f8f8;"><td style="padding:8px;font-weight:bold;">Book</td><td style="padding:8px;">{{title}}</td></tr>
    <tr><td style="padding:8px;font-weight:bold;">Author</td><td style="padding:8px;">{{author}}</td></tr>
    <tr style="background:#f8f8f8;"><td style="padding:8px;font-weight:bold;">Issue Date</td><td style="padding:8px;">{{issue_date}}</td></tr>
    <tr><td style="padding:8px;font-weight:bold;">Due Date</td><td style="padding:8px;color:#e94560;font-weight:bold;">{{due_date}}</td></tr>
  </table>
  <p style="color:#666;font-size:14px;">Fine: ₹2 per day after due date. Renew online before the deadline to avoid fines.</p>
  <p>Happy Reading! 📖</p>
  <p style="color:#999;font-size:12px;">CloudLib – Your Digital Library</p>
</div>
</body></html>
"""

REMINDER_TEMPLATE = """
<html><body style="font-family:Arial,sans-serif;max-width:600px;margin:auto;">
<div style="background:#e94560;padding:20px;border-radius:8px 8px 0 0;">
  <h2 style="color:#fff;margin:0;">⏰ Due Date Reminder</h2>
</div>
<div style="padding:24px;border:1px solid #ddd;border-top:none;border-radius:0 0 8px 8px;">
  <p>Hi <strong>{{name}}</strong>,</p>
  <p>This is a reminder that the following book is due in <strong>{{days}} day(s)</strong>:</p>
  <p style="font-size:18px;color:#1a1a2e;font-weight:bold;">{{title}}</p>
  <p>Due Date: <strong style="color:#e94560;">{{due_date}}</strong></p>
  <p>Please return or renew the book before the due date to avoid fines.</p>
  <p style="color:#999;font-size:12px;">CloudLib – Your Digital Library</p>
</div>
</body></html>
"""

OVERDUE_TEMPLATE = """
<html><body style="font-family:Arial,sans-serif;max-width:600px;margin:auto;">
<div style="background:#c0392b;padding:20px;border-radius:8px 8px 0 0;">
  <h2 style="color:#fff;margin:0;">⚠️ Overdue Notice</h2>
</div>
<div style="padding:24px;border:1px solid #ddd;border-top:none;border-radius:0 0 8px 8px;">
  <p>Hi <strong>{{name}}</strong>,</p>
  <p>The following book is <strong style="color:#c0392b;">{{days}} day(s) overdue</strong>:</p>
  <p style="font-size:18px;font-weight:bold;">{{title}}</p>
  <p>Accumulated Fine: <strong style="color:#c0392b;">₹{{fine}}</strong></p>
  <p>Please return the book immediately to stop further fines accumulating.</p>
  <p style="color:#999;font-size:12px;">CloudLib – Your Digital Library</p>
</div>
</body></html>
"""

RESERVATION_TEMPLATE = """
<html><body style="font-family:Arial,sans-serif;max-width:600px;margin:auto;">
<div style="background:#27ae60;padding:20px;border-radius:8px 8px 0 0;">
  <h2 style="color:#fff;margin:0;">🔖 Book Ready for Pickup!</h2>
</div>
<div style="padding:24px;border:1px solid #ddd;border-top:none;border-radius:0 0 8px 8px;">
  <p>Hi <strong>{{name}}</strong>,</p>
  <p>Great news! The book you reserved is now available:</p>
  <p style="font-size:18px;font-weight:bold;color:#1a1a2e;">{{title}}</p>
  <p>Please collect it within <strong>48 hours</strong> or the reservation will be cancelled.</p>
  <p style="color:#999;font-size:12px;">CloudLib – Your Digital Library</p>
</div>
</body></html>
"""


def _send(to_email: str, subject: str, html_body: str):
    """Send an email; silently fails so it never blocks the API."""
    try:
        msg = Message(subject=subject, recipients=[to_email], html=html_body)
        mail.send(msg)
    except Exception as e:
        current_app.logger.warning(f"[EMAIL] Failed to send to {to_email}: {e}")


def _render(template: str, **ctx) -> str:
    for k, v in ctx.items():
        template = template.replace('{{' + k + '}}', str(v))
    return template


# ─── Public helpers ──────────────────────────────────────────

def send_issue_email(user, book, tx):
    html = _render(ISSUE_TEMPLATE,
                   name=user.name,
                   title=book.title,
                   author=book.author,
                   issue_date=tx.issue_date.strftime('%d %b %Y'),
                   due_date=tx.due_date.strftime('%d %b %Y'))
    _send(user.email, f'Book Issued: {book.title}', html)


def send_due_reminder_email(user, book, tx, days_left: int):
    html = _render(REMINDER_TEMPLATE,
                   name=user.name,
                   title=book.title,
                   days=days_left,
                   due_date=tx.due_date.strftime('%d %b %Y'))
    _send(user.email, f'Reminder: "{book.title}" due in {days_left} day(s)', html)


def send_overdue_email(user, book, tx):
    days = tx.days_overdue()
    fine = tx.fine_amount or tx.calc_fine(2.0)
    html = _render(OVERDUE_TEMPLATE,
                   name=user.name,
                   title=book.title,
                   days=days,
                   fine=f'{float(fine):.2f}')
    _send(user.email, f'Overdue Notice: "{book.title}"', html)


def send_reservation_ready_email(user, book):
    html = _render(RESERVATION_TEMPLATE, name=user.name, title=book.title)
    _send(user.email, f'Your reserved book "{book.title}" is ready!', html)
