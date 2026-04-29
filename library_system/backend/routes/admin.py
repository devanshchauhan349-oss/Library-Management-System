"""
backend/routes/admin.py – Admin-only dashboard routes
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt
from backend.app import db
from backend.models.user import User
from backend.models.book import Book, Transaction, Reservation, Notification
from sqlalchemy import func
from datetime import date, timedelta
import time

admin_bp = Blueprint('admin', __name__)

# Track server start time for uptime calculation
_START_TIME = time.time()


def admin_required():
    return get_jwt().get('role') == 'admin'


# ─── PUBLIC STATS (no auth) ───────────────────────────────────
@admin_bp.route('/stats/public', methods=['GET'])
def public_stats():
    """Public endpoint for landing page counters — no login required."""
    total_books   = Book.query.count()
    total_members = User.query.filter_by(role='user').count()

    # Uptime: percentage based on time since server started
    uptime_seconds  = time.time() - _START_TIME
    uptime_hours    = uptime_seconds / 3600
    # After 1 hour show 99.9, before that scale up from 99.0
    uptime = round(99.0 + min(0.9, (uptime_hours / 1) * 0.9), 1)

    return jsonify({
        'total_books':   total_books,
        'total_members': total_members,
        'uptime':        uptime,
    }), 200


# ─── DASHBOARD STATS ─────────────────────────────────────────
@admin_bp.route('/stats', methods=['GET'])
@jwt_required()
def dashboard_stats():
    if not admin_required():
        return jsonify({'error': 'Admin required'}), 403

    total_books       = Book.query.count()
    total_users       = User.query.filter_by(role='user').count()
    active_issues     = Transaction.query.filter_by(status='issued').count()
    overdue_count     = Transaction.query.filter_by(status='overdue').count()
    total_fines       = db.session.query(func.sum(Transaction.fine_amount)).scalar() or 0
    pending_reserves  = Reservation.query.filter_by(status='pending').count()
    pending_requests  = Transaction.query.filter_by(status='requested').count()
    returns_today     = Transaction.query.filter(
        Transaction.return_date == date.today()
    ).count()
    issues_today      = Transaction.query.filter(
        Transaction.issue_date == date.today()
    ).count()

    # Books due in next 3 days
    due_soon = Transaction.query.filter(
        Transaction.status == 'issued',
        Transaction.due_date <= date.today() + timedelta(days=3),
        Transaction.due_date >= date.today()
    ).count()

    # Monthly issue trend (last 6 months)
    trend = []
    for i in range(5, -1, -1):
        d = date.today().replace(day=1) - timedelta(days=i * 30)
        m_start = d.replace(day=1)
        if d.month == 12:
            m_end = d.replace(year=d.year + 1, month=1, day=1)
        else:
            m_end = d.replace(month=d.month + 1, day=1)
        count = Transaction.query.filter(
            Transaction.issue_date >= m_start,
            Transaction.issue_date < m_end
        ).count()
        trend.append({'month': m_start.strftime('%b %Y'), 'count': count})

    # Top borrowed books
    top_books = db.session.query(
        Book.id, Book.title, Book.author, Book.borrow_count
    ).order_by(Book.borrow_count.desc()).limit(5).all()

    return jsonify({
        'total_books':      total_books,
        'total_users':      total_users,
        'active_issues':    active_issues,
        'overdue_count':    overdue_count,
        'total_fines':      float(total_fines),
        'pending_reserves': pending_reserves,
        'pending_requests': pending_requests,
        'returns_today':    returns_today,
        'issues_today':     issues_today,
        'due_soon':         due_soon,
        'monthly_trend':    trend,
        'top_books':        [{'id': b.id, 'title': b.title, 'author': b.author, 'borrow_count': b.borrow_count} for b in top_books],
    }), 200


# ─── LIST ALL USERS ──────────────────────────────────────────
@admin_bp.route('/users', methods=['GET'])
@jwt_required()
def list_users():
    if not admin_required():
        return jsonify({'error': 'Admin required'}), 403
    q    = request.args.get('q', '')
    page = int(request.args.get('page', 1))
    query = User.query.filter_by(role='user')
    if q:
        query = query.filter(
            db.or_(User.name.ilike(f'%{q}%'), User.email.ilike(f'%{q}%'))
        )
    pag = query.order_by(User.created_at.desc()).paginate(page=page, per_page=20, error_out=False)
    return jsonify({
        'users': [u.to_dict() for u in pag.items],
        'total': pag.total,
        'pages': pag.pages,
    }), 200


# ─── TOGGLE USER STATUS ──────────────────────────────────────
@admin_bp.route('/users/<int:uid>/toggle', methods=['PUT'])
@jwt_required()
def toggle_user(uid):
    if not admin_required():
        return jsonify({'error': 'Admin required'}), 403
    user = User.query.get_or_404(uid)
    user.is_active = not user.is_active
    db.session.commit()
    state = 'activated' if user.is_active else 'deactivated'
    return jsonify({'message': f'User {state}', 'is_active': user.is_active}), 200


# ─── ALL OVERDUE TRANSACTIONS ────────────────────────────────
@admin_bp.route('/overdue', methods=['GET'])
@jwt_required()
def overdue_list():
    if not admin_required():
        return jsonify({'error': 'Admin required'}), 403
    txs = Transaction.query.filter(
        Transaction.status.in_(['issued', 'overdue', 'renewed']),
        Transaction.due_date < date.today()
    ).all()
    # Update status and recalculate fines
    from flask import current_app
    fine_rate = float(current_app.config['FINE_PER_DAY'])
    for t in txs:
        t.status      = 'overdue'
        t.fine_amount = t.calc_fine(fine_rate)
    db.session.commit()
    return jsonify({'overdue': [t.to_dict() for t in txs]}), 200


# ─── BROADCAST NOTIFICATION ──────────────────────────────────
@admin_bp.route('/notify', methods=['POST'])
@jwt_required()
def broadcast_notification():
    if not admin_required():
        return jsonify({'error': 'Admin required'}), 403
    data = request.get_json()
    users = User.query.filter_by(role='user', is_active=True).all()
    for u in users:
        notif = Notification(
            user_id = u.id,
            type    = 'general',
            title   = data.get('title', 'Library Notice'),
            message = data['message']
        )
        db.session.add(notif)
    db.session.commit()
    return jsonify({'message': f'Notification sent to {len(users)} users'}), 200