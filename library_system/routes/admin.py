"""
routes/admin.py - Admin dashboard routes
routes/chatbot.py - Chatbot API route
"""
from flask import Blueprint, request, jsonify, current_app
from flask_login import login_required, current_user
from functools import wraps
from datetime import date, timedelta
from models import db, User, Book, Transaction, Reservation, Notification, ChatHistory, FinePayment
from utils.chatbot import LibraryChatbot

# ─── Admin Routes ─────────────────────────────────────────────────────────────

admin_bp = Blueprint('admin', __name__, url_prefix='/api/admin')

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            return jsonify({'error': 'Admin access required'}), 403
        return f(*args, **kwargs)
    return decorated


@admin_bp.route('/dashboard', methods=['GET'])
@login_required
@admin_required
def dashboard():
    """Admin dashboard statistics"""
    today = date.today()
    month_start = today.replace(day=1)

    stats = {
        'total_books': Book.query.count(),
        'total_users': User.query.filter_by(role='user').count(),
        'active_issues': Transaction.query.filter(
            Transaction.status.in_(['issued', 'overdue'])).count(),
        'overdue_count': Transaction.query.filter_by(status='overdue').count(),
        'total_transactions': Transaction.query.count(),
        'monthly_issues': Transaction.query.filter(
            Transaction.issue_date >= month_start).count(),
        'pending_reservations': Reservation.query.filter_by(status='pending').count(),
        'total_fines': float(db.session.query(
            db.func.sum(Transaction.fine_amount)).filter(
            Transaction.fine_paid == False,
            Transaction.fine_amount > 0).scalar() or 0),
        'available_books': Book.query.filter(Book.available_copies > 0).count(),
    }

    # Recent transactions
    recent_txns = Transaction.query.order_by(
        Transaction.created_at.desc()).limit(10).all()

    # Overdue books
    overdue = Transaction.query.filter_by(status='overdue').order_by(
        Transaction.due_date.asc()).limit(10).all()

    # Popular books
    popular_books = Book.query.order_by(Book.borrow_count.desc()).limit(5).all()

    return jsonify({
        'stats': stats,
        'recent_transactions': [t.to_dict() for t in recent_txns],
        'overdue_transactions': [t.to_dict() for t in overdue],
        'popular_books': [b.to_dict() for b in popular_books]
    }), 200


@admin_bp.route('/users', methods=['GET'])
@login_required
@admin_required
def get_users():
    """List all users"""
    page = request.args.get('page', 1, type=int)
    q = request.args.get('q', '')
    per_page = 20

    query = User.query.filter_by(role='user')
    if q:
        search = f'%{q}%'
        query = query.filter(db.or_(User.name.ilike(search), User.email.ilike(search)))

    paginated = query.order_by(User.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False)

    return jsonify({
        'users': [u.to_dict() for u in paginated.items],
        'total': paginated.total,
        'pages': paginated.pages
    }), 200


@admin_bp.route('/users/<int:user_id>', methods=['PUT'])
@login_required
@admin_required
def update_user(user_id):
    """Update user details (admin)"""
    user = User.query.get_or_404(user_id)
    data = request.get_json()

    for field in ['name', 'phone', 'address', 'is_active']:
        if field in data:
            setattr(user, field, data[field])

    db.session.commit()
    return jsonify({'message': 'User updated', 'user': user.to_dict()}), 200


@admin_bp.route('/users/<int:user_id>/toggle', methods=['POST'])
@login_required
@admin_required
def toggle_user(user_id):
    """Activate/deactivate user"""
    user = User.query.get_or_404(user_id)
    user.is_active = not user.is_active
    db.session.commit()
    status = 'activated' if user.is_active else 'deactivated'
    return jsonify({'message': f'User {status}', 'is_active': user.is_active}), 200


@admin_bp.route('/fines/pay', methods=['POST'])
@login_required
@admin_required
def collect_fine():
    """Mark fine as paid"""
    data = request.get_json()
    transaction_id = data.get('transaction_id')
    payment_method = data.get('payment_method', 'cash')

    txn = Transaction.query.get_or_404(transaction_id)
    if txn.fine_paid:
        return jsonify({'error': 'Fine already paid'}), 400

    import uuid
    payment = FinePayment(
        transaction_id=transaction_id,
        user_id=txn.user_id,
        amount=txn.fine_amount,
        payment_method=payment_method,
        received_by=current_user.id,
        receipt_number=f"REC-{uuid.uuid4().hex[:8].upper()}"
    )
    txn.fine_paid = True
    db.session.add(payment)
    db.session.commit()

    return jsonify({'message': 'Fine collected', 'receipt': payment.receipt_number}), 200


@admin_bp.route('/update-overdue', methods=['POST'])
@login_required
@admin_required
def update_overdue():
    """Update status of overdue transactions"""
    today = date.today()
    overdue_txns = Transaction.query.filter(
        Transaction.status == 'issued',
        Transaction.due_date < today
    ).all()

    count = 0
    fine_per_day = current_app.config.get('FINE_PER_DAY', 5.0)
    for txn in overdue_txns:
        txn.status = 'overdue'
        txn.fine_amount = txn.calculate_fine(fine_per_day)
        count += 1

    db.session.commit()
    return jsonify({'message': f'{count} transactions marked overdue'}), 200


@admin_bp.route('/notifications/send', methods=['POST'])
@login_required
@admin_required
def send_notification():
    """Send notification to a user or all users"""
    data = request.get_json()
    user_id = data.get('user_id')  # None = all users
    title = data.get('title', 'Library Notification')
    message = data.get('message', '')

    if user_id:
        users = [User.query.get(user_id)]
    else:
        users = User.query.filter_by(role='user', is_active=True).all()

    for user in users:
        if user:
            notif = Notification(
                user_id=user.id,
                type='general',
                title=title,
                message=message
            )
            db.session.add(notif)

    db.session.commit()
    return jsonify({'message': f'Notification sent to {len(users)} user(s)'}), 200


@admin_bp.route('/stats/monthly', methods=['GET'])
@login_required
@admin_required
def monthly_stats():
    """Monthly issue statistics for charts"""
    from sqlalchemy import extract, func
    results = db.session.query(
        extract('month', Transaction.issue_date).label('month'),
        extract('year', Transaction.issue_date).label('year'),
        func.count(Transaction.id).label('count')
    ).group_by('year', 'month').order_by('year', 'month').limit(12).all()

    labels = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
              'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
    data = [{'month': labels[int(r.month) - 1], 'year': int(r.year), 'count': r.count}
            for r in results]
    return jsonify(data=data), 200


# ─── Chatbot Routes ───────────────────────────────────────────────────────────

chatbot_bp = Blueprint('chatbot', __name__, url_prefix='/api/chatbot')


@chatbot_bp.route('/message', methods=['POST'])
@login_required
def send_message():
    """Handle chatbot message"""
    data = request.get_json()
    message = data.get('message', '').strip()
    session_id = data.get('session_id', 'default')

    if not message:
        return jsonify({'error': 'Message is required'}), 400
    if len(message) > 500:
        return jsonify({'error': 'Message too long'}), 400

    # Get conversation history
    history = ChatHistory.query.filter_by(
        user_id=current_user.id, session_id=session_id
    ).order_by(ChatHistory.created_at.asc()).limit(10).all()
    history_dicts = [{'role': h.role, 'message': h.message} for h in history]

    # Get AI response
    api_key = current_app.config.get('ANTHROPIC_API_KEY')
    bot = LibraryChatbot(api_key=api_key)
    response = bot.get_response(
        message=message,
        user=current_user,
        history=history_dicts,
        db_context=db
    )

    # Save conversation
    user_msg = ChatHistory(user_id=current_user.id, session_id=session_id,
                           role='user', message=message)
    bot_msg = ChatHistory(user_id=current_user.id, session_id=session_id,
                          role='assistant', message=response)
    db.session.add_all([user_msg, bot_msg])
    db.session.commit()

    return jsonify({'response': response, 'session_id': session_id}), 200


@chatbot_bp.route('/history', methods=['GET'])
@login_required
def get_history():
    """Get chatbot conversation history"""
    session_id = request.args.get('session_id', 'default')
    history = ChatHistory.query.filter_by(
        user_id=current_user.id, session_id=session_id
    ).order_by(ChatHistory.created_at.asc()).limit(50).all()
    return jsonify(history=[{'role': h.role, 'message': h.message,
                              'time': str(h.created_at)} for h in history]), 200


# ─── Notifications Routes ─────────────────────────────────────────────────────

notifications_bp = Blueprint('notifications', __name__, url_prefix='/api/notifications')


@notifications_bp.route('/', methods=['GET'])
@login_required
def get_notifications():
    """Get user notifications"""
    notifs = Notification.query.filter_by(
        user_id=current_user.id
    ).order_by(Notification.created_at.desc()).limit(20).all()
    unread = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
    return jsonify(
        notifications=[n.to_dict() for n in notifs],
        unread_count=unread
    ), 200


@notifications_bp.route('/read-all', methods=['POST'])
@login_required
def mark_all_read():
    """Mark all notifications as read"""
    Notification.query.filter_by(user_id=current_user.id, is_read=False).update({'is_read': True})
    db.session.commit()
    return jsonify({'message': 'All notifications marked as read'}), 200
