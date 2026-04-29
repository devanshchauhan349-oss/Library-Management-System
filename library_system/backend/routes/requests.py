"""
backend/routes/requests.py – User borrow/return request handling
"""
from datetime import date, timedelta
from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt, get_jwt_identity
from backend.app import db
from backend.models.book import Book, Transaction, Notification
from backend.models.user import User

requests_bp = Blueprint('requests', __name__)


def admin_required():
    return get_jwt().get('role') == 'admin'


# ─── GET ALL PENDING REQUESTS ────────────────────────────────
@requests_bp.route('/pending-requests', methods=['GET'])
@jwt_required()
def pending_requests():
    if not admin_required():
        return jsonify({'error': 'Admin required'}), 403

    # Borrow requests = transactions with status 'requested'
    borrow_reqs = Transaction.query.filter_by(status='requested').all()

    results = []

    for tx in borrow_reqs:
        results.append({
            'type':       'issue',
            'tx_id':      tx.id,
            'notif_id':   tx.id,   # use tx id as reference
            'user_id':    tx.user_id,
            'user_name':  tx.user.name  if tx.user  else 'Unknown',
            'user_email': tx.user.email if tx.user  else '',
            'book_id':    tx.book_id,
            'book_name':  tx.book.title if tx.book  else 'Unknown',
            'created_at': tx.created_at.isoformat() if tx.created_at else None,
        })

    return jsonify({'requests': results}), 200


# ─── APPROVE BORROW REQUEST ──────────────────────────────────
@requests_bp.route('/approve-issue', methods=['POST'])
@jwt_required()
def approve_issue():
    if not admin_required():
        return jsonify({'error': 'Admin required'}), 403

    data     = request.get_json()
    notif_id = data.get('notif_id')   # this is actually the tx_id
    uid      = data.get('user_id')
    book_id  = data.get('book_id')

    # Find the pending transaction
    tx = Transaction.query.filter_by(
        id=notif_id, status='requested'
    ).first()

    if not tx:
        # Fallback: find by user_id + book_id
        tx = Transaction.query.filter_by(
            user_id=uid, book_id=book_id, status='requested'
        ).first()

    if not tx:
        return jsonify({'error': 'Pending request not found'}), 404

    book = tx.book
    user = tx.user

    # Checks
    if book.available_copies <= 0:
        return jsonify({'error': 'No copies available'}), 409

    max_books = int(current_app.config['MAX_BOOKS_PER_USER'])
    if user.active_borrow_count() >= max_books:
        return jsonify({'error': f'User already has {max_books} books issued'}), 409

    if float(user.fine_balance or 0) > 0:
        return jsonify({'error': 'User has outstanding fines'}), 409

    admin_id = int(get_jwt_identity())
    tx.status    = 'issued'
    tx.issued_by = admin_id
    tx.issue_date = date.today()
    loan_days = int(current_app.config['LOAN_PERIOD_DAYS'])
    tx.due_date  = date.today() + timedelta(days=loan_days)

    book.available_copies -= 1
    book.borrow_count     += 1

    # Notify user
    notif = Notification(
        user_id = user.id,
        type    = 'general',
        title   = '✅ Borrow Request Approved!',
        message = f'Your request for "{book.title}" has been approved. '
                  f'Due date: {tx.due_date.strftime("%d %b %Y")}. '
                  f'Please collect the book from the library.'
    )
    db.session.add(notif)
    db.session.commit()

    try:
        from backend.utils.email_service import send_issue_email
        send_issue_email(user, book, tx)
    except Exception:
        pass

    return jsonify({
        'message': f'Request approved! "{book.title}" issued to {user.name}.',
        'transaction': tx.to_dict()
    }), 200


# ─── APPROVE RETURN REQUEST ──────────────────────────────────
@requests_bp.route('/approve-return', methods=['POST'])
@jwt_required()
def approve_return():
    if not admin_required():
        return jsonify({'error': 'Admin required'}), 403

    data  = request.get_json()
    tx_id = data.get('tx_id')
    tx    = Transaction.query.get_or_404(tx_id)

    if tx.status == 'returned':
        return jsonify({'error': 'Book already returned'}), 409

    book = tx.book
    user = tx.user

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
            message = f'A fine of ₹{fine:.2f} applied for late return of "{book.title}".'
        )
        db.session.add(notif)
    else:
        notif = Notification(
            user_id = user.id,
            type    = 'general',
            title   = '✅ Return Confirmed',
            message = f'Your return of "{book.title}" has been confirmed. Thank you!'
        )
        db.session.add(notif)

    book.available_copies += 1
    db.session.commit()

    # Notify next reservation if any
    from backend.routes.transactions import _fulfill_next_reservation
    _fulfill_next_reservation(book)

    return jsonify({
        'message': 'Return approved successfully.',
        'fine':    fine,
        'transaction': tx.to_dict()
    }), 200


# ─── REJECT REQUEST ──────────────────────────────────────────
@requests_bp.route('/reject-request', methods=['POST'])
@jwt_required()
def reject_request():
    if not admin_required():
        return jsonify({'error': 'Admin required'}), 403

    data      = request.get_json()
    notif_id  = data.get('notif_id')   # tx_id
    uid       = data.get('user_id')
    book_name = data.get('book_name', 'the book')
    reason    = data.get('reason', 'Request rejected by admin.')

    # Delete the pending transaction
    tx = Transaction.query.filter_by(
        id=notif_id, status='requested'
    ).first()
    if tx:
        db.session.delete(tx)

    # Notify user
    if uid:
        notif = Notification(
            user_id = int(uid),
            type    = 'general',
            title   = '❌ Borrow Request Rejected',
            message = f'Your request to borrow "{book_name}" was rejected. Reason: {reason}'
        )
        db.session.add(notif)

    db.session.commit()
    return jsonify({'message': 'Request rejected and user notified.'}), 200