"""
backend/routes/issue_requests.py – Users can request to issue/return books
Admin approves or rejects the requests
"""
from datetime import date, timedelta
from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from backend.app import db
from backend.models.book import Book, Transaction, Notification
from backend.models.user import User

req_bp = Blueprint('issue_requests', __name__)


# ── In-memory request store (use DB table in production) ─────
# We store requests in the notifications table with type='general'
# and a special prefix so no extra migration is needed

def admin_required():
    return get_jwt().get('role') == 'admin'


# ─── USER: Request to borrow a book ──────────────────────────
@req_bp.route('/request-issue', methods=['POST'])
@jwt_required()
def request_issue():
    uid  = get_jwt_identity()
    data = request.get_json()
    book_id = data.get('book_id')
    if not book_id:
        return jsonify({'error': 'book_id required'}), 400

    book = Book.query.get_or_404(book_id)
    user = User.query.get_or_404(uid)

    if book.available_copies <= 0:
        return jsonify({'error': 'No copies available. Please reserve instead.'}), 409

    max_books = int(current_app.config['MAX_BOOKS_PER_USER'])
    if user.active_borrow_count() >= max_books:
        return jsonify({'error': f'You already have {max_books} books issued.'}), 409

    if float(user.fine_balance or 0) > 0:
        return jsonify({'error': 'Please clear your outstanding fines first.'}), 409

    # Notify admin
    admins = User.query.filter_by(role='admin').all()
    for admin in admins:
        notif = Notification(
            user_id = admin.id,
            type    = 'general',
            title   = f'📚 Issue Request from {user.name}',
            message = f'REQUEST_ISSUE|user_id:{uid}|book_id:{book_id}|book:{book.title}|user:{user.name}|email:{user.email}'
        )
        db.session.add(notif)

    # Notify user
    user_notif = Notification(
        user_id = uid,
        type    = 'general',
        title   = 'Issue Request Submitted',
        message = f'Your request to borrow "{book.title}" has been submitted. Admin will process it shortly.'
    )
    db.session.add(user_notif)
    db.session.commit()

    return jsonify({'message': f'Request to borrow "{book.title}" submitted successfully! Admin will process it soon.'}), 201


# ─── USER: Request to return a book ──────────────────────────
@req_bp.route('/request-return', methods=['POST'])
@jwt_required()
def request_return():
    uid  = get_jwt_identity()
    data = request.get_json()
    tx_id = data.get('transaction_id')
    if not tx_id:
        return jsonify({'error': 'transaction_id required'}), 400

    tx   = Transaction.query.get_or_404(tx_id)
    user = User.query.get_or_404(uid)

    if tx.user_id != uid:
        return jsonify({'error': 'Not your transaction'}), 403
    if tx.status == 'returned':
        return jsonify({'error': 'Book already returned'}), 409

    # Notify admin
    admins = User.query.filter_by(role='admin').all()
    for admin in admins:
        notif = Notification(
            user_id = admin.id,
            type    = 'general',
            title   = f'🔄 Return Request from {user.name}',
            message = f'REQUEST_RETURN|tx_id:{tx_id}|book:{tx.book.title}|user:{user.name}|email:{user.email}'
        )
        db.session.add(notif)

    # Notify user
    user_notif = Notification(
        user_id = uid,
        type    = 'general',
        title   = 'Return Request Submitted',
        message = f'Your request to return "{tx.book.title}" has been submitted. Admin will process it shortly.'
    )
    db.session.add(user_notif)
    db.session.commit()

    return jsonify({'message': f'Return request for "{tx.book.title}" submitted! Admin will process it soon.'}), 201


# ─── ADMIN: Get all pending requests ─────────────────────────
@req_bp.route('/pending-requests', methods=['GET'])
@jwt_required()
def pending_requests():
    if not admin_required():
        return jsonify({'error': 'Admin required'}), 403

    # Find all admin notifications that are requests
    admins = User.query.filter_by(role='admin').all()
    if not admins:
        return jsonify({'requests': []}), 200

    admin_id = get_jwt_identity()
    notifs = Notification.query.filter(
        Notification.user_id == admin_id,
        Notification.is_read == False,
        Notification.message.like('REQUEST_%')
    ).order_by(Notification.created_at.desc()).all()

    requests_list = []
    for n in notifs:
        parts = {}
        for part in n.message.split('|'):
            if ':' in part:
                k, v = part.split(':', 1)
                parts[k] = v
        requests_list.append({
            'notif_id':    n.id,
            'title':       n.title,
            'type':        'issue' if 'REQUEST_ISSUE' in n.message else 'return',
            'user_id':     parts.get('user_id'),
            'book_id':     parts.get('book_id'),
            'tx_id':       parts.get('tx_id'),
            'book_name':   parts.get('book'),
            'user_name':   parts.get('user'),
            'user_email':  parts.get('email'),
            'created_at':  n.created_at.isoformat() if n.created_at else None,
        })

    return jsonify({'requests': requests_list}), 200


# ─── ADMIN: Approve issue request ────────────────────────────
@req_bp.route('/approve-issue', methods=['POST'])
@jwt_required()
def approve_issue():
    if not admin_required():
        return jsonify({'error': 'Admin required'}), 403

    data     = request.get_json()
    uid      = int(data.get('user_id'))
    book_id  = int(data.get('book_id'))
    notif_id = data.get('notif_id')
    admin_id = get_jwt_identity()

    user = User.query.get_or_404(uid)
    book = Book.query.get_or_404(book_id)

    if book.available_copies <= 0:
        return jsonify({'error': 'No copies available now'}), 409

    loan_days = int(current_app.config['LOAN_PERIOD_DAYS'])
    tx = Transaction(
        user_id   = uid,
        book_id   = book_id,
        issue_date= date.today(),
        due_date  = date.today() + timedelta(days=loan_days),
        status    = 'issued',
        issued_by = admin_id
    )
    book.available_copies -= 1
    book.borrow_count     += 1
    db.session.add(tx)

    # Mark notif as read
    if notif_id:
        n = Notification.query.get(notif_id)
        if n: n.is_read = True

    # Notify user
    notif = Notification(
        user_id = uid,
        type    = 'general',
        title   = '✅ Issue Request Approved!',
        message = f'Your request to borrow "{book.title}" has been approved! Due date: {tx.due_date.strftime("%d %b %Y")}. Please collect the book from the library.'
    )
    db.session.add(notif)
    db.session.commit()

    return jsonify({'message': f'Book issued to {user.name}!', 'transaction': tx.to_dict()}), 201


# ─── ADMIN: Approve return request ───────────────────────────
@req_bp.route('/approve-return', methods=['POST'])
@jwt_required()
def approve_return():
    if not admin_required():
        return jsonify({'error': 'Admin required'}), 403

    data     = request.get_json()
    tx_id    = int(data.get('tx_id'))
    notif_id = data.get('notif_id')

    tx   = Transaction.query.get_or_404(tx_id)
    user = tx.user
    book = tx.book

    if tx.status == 'returned':
        return jsonify({'error': 'Already returned'}), 409

    tx.return_date = date.today()
    tx.status      = 'returned'

    fine_rate = float(current_app.config['FINE_PER_DAY'])
    fine = tx.calc_fine(fine_rate)
    if fine > 0:
        tx.fine_amount = fine
        user.fine_balance = float(user.fine_balance or 0) + fine

    book.available_copies += 1

    if notif_id:
        n = Notification.query.get(notif_id)
        if n: n.is_read = True

    msg = f'Your return of "{book.title}" has been processed.'
    if fine > 0:
        msg += f' A fine of ₹{fine:.2f} has been applied for late return.'

    notif = Notification(
        user_id = user.id,
        type    = 'general',
        title   = '✅ Return Processed',
        message = msg
    )
    db.session.add(notif)
    db.session.commit()

    return jsonify({'message': 'Return processed!', 'fine': fine}), 200


# ─── ADMIN: Reject a request ─────────────────────────────────
@req_bp.route('/reject-request', methods=['POST'])
@jwt_required()
def reject_request():
    if not admin_required():
        return jsonify({'error': 'Admin required'}), 403

    data     = request.get_json()
    notif_id = data.get('notif_id')
    user_id  = data.get('user_id')
    reason   = data.get('reason', 'Request rejected by admin.')
    book_name= data.get('book_name', 'the book')

    if notif_id:
        n = Notification.query.get(notif_id)
        if n: n.is_read = True

    if user_id:
        notif = Notification(
            user_id = int(user_id),
            type    = 'general',
            title   = '❌ Request Rejected',
            message = f'Your request for "{book_name}" was rejected. Reason: {reason}'
        )
        db.session.add(notif)

    db.session.commit()
    return jsonify({'message': 'Request rejected'}), 200
