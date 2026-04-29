"""
backend/routes/transactions.py – Issue, Return, Renew, Fine routes
"""
from datetime import date, timedelta
from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from backend.app import db
from backend.models.book import Book, Transaction, Notification
from backend.models.user import User

tx_bp = Blueprint('transactions', __name__)


def admin_required():
    return get_jwt().get('role') == 'admin'


# ─── USER: REQUEST TO BORROW ─────────────────────────────────
@tx_bp.route('/request-issue', methods=['POST'])
@jwt_required()
def request_issue():
    """User requests to borrow a book — admin must approve via /issue."""
    uid     = int(get_jwt_identity())
    data    = request.get_json()
    book_id = data.get('book_id')
    if not book_id:
        return jsonify({'error': 'book_id is required'}), 400

    user = User.query.get_or_404(uid)
    book = Book.query.get_or_404(book_id)

    # Checks
    max_books = int(current_app.config['MAX_BOOKS_PER_USER'])
    if user.active_borrow_count() >= max_books:
        return jsonify({'error': f'You already have {max_books} books issued'}), 409
    if book.available_copies <= 0:
        return jsonify({'error': 'No copies available. Try reserving instead.'}), 409
    if float(user.fine_balance or 0) > 0:
        return jsonify({'error': 'You have outstanding fines. Please clear them before borrowing.'}), 409

    # Check if user already has this book issued
    already = Transaction.query.filter_by(
        user_id=uid, book_id=book_id
    ).filter(Transaction.status.in_(['issued', 'renewed'])).first()
    if already:
        return jsonify({'error': 'You already have this book issued'}), 409

    # Check if user already requested this book (pending request)
    pending = Transaction.query.filter_by(
        user_id=uid, book_id=book_id, status='requested'
    ).first()
    if pending:
        return jsonify({'error': 'You already have a pending request for this book'}), 409

    # Create a pending transaction (status=requested, admin approves later)
    loan_days = int(current_app.config['LOAN_PERIOD_DAYS'])
    tx = Transaction(
        user_id    = uid,
        book_id    = book_id,
        issue_date = date.today(),
        due_date   = date.today() + timedelta(days=loan_days),
        status     = 'requested',
    )
    db.session.add(tx)

    # Notify admin (general notification to all admins)
    admins = User.query.filter_by(role='admin').all()
    for admin in admins:
        notif = Notification(
            user_id = admin.id,
            type    = 'general',
            title   = 'New Borrow Request',
            message = f'{user.name} has requested to borrow "{book.title}". Please approve or reject.'
        )
        db.session.add(notif)

    # Notify user their request was received
    user_notif = Notification(
        user_id = uid,
        type    = 'general',
        title   = 'Request Received',
        message = f'Your request to borrow "{book.title}" has been sent to the admin for approval.'
    )
    db.session.add(user_notif)
    db.session.commit()

    return jsonify({
        'message': 'Borrow request sent! Admin will approve and notify you to collect the book.',
        'transaction': tx.to_dict()
    }), 201


# ─── ADMIN: APPROVE REQUEST ──────────────────────────────────
@tx_bp.route('/approve/<int:tx_id>', methods=['PUT'])
@jwt_required()
def approve_request(tx_id):
    """Admin approves a user's borrow request."""
    if not admin_required():
        return jsonify({'error': 'Admin required'}), 403

    tx   = Transaction.query.get_or_404(tx_id)
    if tx.status != 'requested':
        return jsonify({'error': 'This transaction is not a pending request'}), 409

    book = tx.book
    user = tx.user

    if book.available_copies <= 0:
        return jsonify({'error': 'No copies available'}), 409

    admin_id = int(get_jwt_identity())
    tx.status    = 'issued'
    tx.issued_by = admin_id
    book.available_copies -= 1
    book.borrow_count     += 1

    notif = Notification(
        user_id = user.id,
        type    = 'general',
        title   = 'Request Approved — Collect Your Book!',
        message = f'Your request for "{book.title}" has been approved. Due date: {tx.due_date.strftime("%d %b %Y")}. Please collect from the library.'
    )
    db.session.add(notif)
    db.session.commit()

    try:
        from backend.utils.email_service import send_issue_email
        send_issue_email(user, book, tx)
    except Exception:
        pass

    return jsonify({'message': 'Request approved and book issued', 'transaction': tx.to_dict()}), 200


# ─── ADMIN: REJECT REQUEST ───────────────────────────────────
@tx_bp.route('/reject/<int:tx_id>', methods=['PUT'])
@jwt_required()
def reject_request(tx_id):
    """Admin rejects a user's borrow request."""
    if not admin_required():
        return jsonify({'error': 'Admin required'}), 403

    tx = Transaction.query.get_or_404(tx_id)
    if tx.status != 'requested':
        return jsonify({'error': 'This transaction is not a pending request'}), 409

    data   = request.get_json() or {}
    reason = data.get('reason', 'No reason provided')

    notif = Notification(
        user_id = tx.user_id,
        type    = 'general',
        title   = 'Borrow Request Rejected',
        message = f'Your request for "{tx.book.title}" was rejected. Reason: {reason}'
    )
    db.session.add(notif)
    db.session.delete(tx)
    db.session.commit()

    return jsonify({'message': 'Request rejected'}), 200


# ─── ISSUE BOOK (admin direct issue) ─────────────────────────
@tx_bp.route('/issue', methods=['POST'])
@jwt_required()
def issue_book():
    if not admin_required():
        return jsonify({'error': 'Only admin can issue books'}), 403

    data    = request.get_json()
    uid     = data.get('user_id')
    book_id = data.get('book_id')
    if not uid or not book_id:
        return jsonify({'error': 'user_id and book_id required'}), 400

    user     = User.query.get_or_404(uid)
    book     = Book.query.get_or_404(book_id)
    admin_id = int(get_jwt_identity())

    max_books = int(current_app.config['MAX_BOOKS_PER_USER'])
    if user.active_borrow_count() >= max_books:
        return jsonify({'error': f'User already has {max_books} books issued'}), 409
    if book.available_copies <= 0:
        return jsonify({'error': 'No copies available'}), 409
    if float(user.fine_balance or 0) > 0:
        return jsonify({'error': 'User has outstanding fines. Clear before issuing.'}), 409

    loan_days = int(current_app.config['LOAN_PERIOD_DAYS'])
    tx = Transaction(
        user_id    = uid,
        book_id    = book_id,
        issue_date = date.today(),
        due_date   = date.today() + timedelta(days=loan_days),
        status     = 'issued',
        issued_by  = admin_id
    )
    book.available_copies -= 1
    book.borrow_count     += 1
    db.session.add(tx)

    notif = Notification(
        user_id = uid,
        type    = 'general',
        title   = 'Book Issued',
        message = f'"{book.title}" has been issued to you. Due date: {tx.due_date.strftime("%d %b %Y")}.'
    )
    db.session.add(notif)
    db.session.commit()

    try:
        from backend.utils.email_service import send_issue_email
        send_issue_email(user, book, tx)
    except Exception:
        pass

    return jsonify({'message': 'Book issued successfully', 'transaction': tx.to_dict()}), 201


# ─── RETURN BOOK ─────────────────────────────────────────────
@tx_bp.route('/return/<int:tx_id>', methods=['PUT'])
@jwt_required()
def return_book(tx_id):
    if not admin_required():
        return jsonify({'error': 'Only admin can process returns'}), 403

    tx   = Transaction.query.get_or_404(tx_id)
    book = tx.book
    user = tx.user

    if tx.status == 'returned':
        return jsonify({'error': 'Book already returned'}), 409

    tx.return_date = date.today()
    tx.status      = 'returned'

    fine_rate = float(current_app.config['FINE_PER_DAY'])
    fine = tx.calc_fine(fine_rate)
    if fine > 0:
        tx.fine_amount    = fine
        user.fine_balance = float(user.fine_balance or 0) + fine
        notif = Notification(
            user_id = user.id,
            type    = 'fine',
            title   = 'Fine Applied',
            message = f'A fine of ₹{fine:.2f} has been applied for late return of "{book.title}".'
        )
        db.session.add(notif)

    book.available_copies += 1
    db.session.commit()
    _fulfill_next_reservation(book)

    return jsonify({'message': 'Book returned', 'fine': fine, 'transaction': tx.to_dict()}), 200


# ─── RENEW BOOK ──────────────────────────────────────────────
@tx_bp.route('/renew/<int:tx_id>', methods=['PUT'])
@jwt_required()
def renew_book(tx_id):
    claims = get_jwt()
    uid    = get_jwt_identity()
    tx     = Transaction.query.get_or_404(tx_id)

    if claims.get('role') != 'admin' and tx.user_id != uid:
        return jsonify({'error': 'Not authorised'}), 403

    max_renewals = int(current_app.config['MAX_RENEWALS'])
    if tx.renewed_count >= max_renewals:
        return jsonify({'error': f'Maximum {max_renewals} renewals reached'}), 409
    if tx.status == 'returned':
        return jsonify({'error': 'Book already returned'}), 409

    from backend.models.book import Reservation
    has_reservation = Reservation.query.filter_by(
        book_id=tx.book_id, status='pending'
    ).count()
    if has_reservation:
        return jsonify({'error': 'Book is reserved by another user – cannot renew'}), 409

    loan_days       = int(current_app.config['LOAN_PERIOD_DAYS'])
    tx.due_date     = date.today() + timedelta(days=loan_days)
    tx.status       = 'renewed'
    tx.renewed_count += 1
    db.session.commit()
    return jsonify({'message': 'Book renewed', 'transaction': tx.to_dict()}), 200


# ─── PAY FINE ────────────────────────────────────────────────
@tx_bp.route('/pay-fine', methods=['POST'])
@jwt_required()
def pay_fine():
    if not admin_required():
        return jsonify({'error': 'Admin required'}), 403
    data = request.get_json()
    uid  = data.get('user_id')
    user = User.query.get_or_404(uid)

    unpaid = Transaction.query.filter_by(user_id=uid, fine_paid=False).filter(
        Transaction.fine_amount > 0
    ).all()
    for t in unpaid:
        t.fine_paid = True

    amount = float(user.fine_balance or 0)
    user.fine_balance = 0.00
    db.session.commit()
    return jsonify({'message': f'Fine of ₹{amount:.2f} cleared', 'amount': amount}), 200


# ─── LIST TRANSACTIONS ────────────────────────────────────────
@tx_bp.route('', methods=['GET'])
@jwt_required()
def list_transactions():
    claims  = get_jwt()
    uid     = get_jwt_identity()
    status  = request.args.get('status')
    page    = int(request.args.get('page', 1))

    query = Transaction.query
    if claims.get('role') != 'admin':
        query = query.filter_by(user_id=uid)
    if status:
        query = query.filter_by(status=status)

    paginated = query.order_by(Transaction.created_at.desc()).paginate(
        page=page, per_page=20, error_out=False
    )
    return jsonify({
        'transactions': [t.to_dict() for t in paginated.items],
        'total': paginated.total,
        'pages': paginated.pages,
    }), 200


def _fulfill_next_reservation(book: Book):
    from backend.models.book import Reservation, Notification
    from datetime import datetime
    next_res = Reservation.query.filter_by(
        book_id=book.id, status='pending'
    ).order_by(Reservation.reserved_at).first()
    if next_res:
        next_res.status     = 'ready'
        next_res.expires_at = datetime.utcnow() + timedelta(hours=48)
        notif = Notification(
            user_id = next_res.user_id,
            type    = 'reservation',
            title   = 'Book Available!',
            message = f'"{book.title}" is now available. Please collect within 48 hours or your reservation will be cancelled.'
        )
        db.session.add(notif)
        db.session.commit()
        try:
            from backend.utils.email_service import send_reservation_ready_email
            send_reservation_ready_email(next_res.user, book)
        except Exception:
            pass