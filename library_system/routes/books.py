"""
routes/books.py - Book management and transaction routes
"""
from flask import Blueprint, request, jsonify, current_app
from flask_login import login_required, current_user
from datetime import date, timedelta
from functools import wraps
from models import db, Book, Category, Transaction, Reservation, Review, Notification
from utils.email_service import email_service
from utils.recommendations import RecommendationEngine

books_bp = Blueprint('books', __name__, url_prefix='/api/books')
transactions_bp = Blueprint('transactions', __name__, url_prefix='/api/transactions')


def admin_required(f):
    """Decorator to restrict routes to admin users"""
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            return jsonify({'error': 'Admin access required'}), 403
        return f(*args, **kwargs)
    return decorated


# ─── Book Routes ──────────────────────────────────────────────────────────────

@books_bp.route('/', methods=['GET'])
def get_books():
    """Get all books with search, filter, and pagination"""
    q = request.args.get('q', '')
    category_id = request.args.get('category_id', type=int)
    available_only = request.args.get('available', 'false').lower() == 'true'
    page = request.args.get('page', 1, type=int)
    per_page = current_app.config.get('BOOKS_PER_PAGE', 12)
    sort = request.args.get('sort', 'title')  # title, rating, borrow_count, year

    query = Book.query

    if q:
        search = f'%{q}%'
        query = query.filter(
            db.or_(
                Book.title.ilike(search),
                Book.author.ilike(search),
                Book.isbn.ilike(search),
                Book.tags.ilike(search),
                Book.description.ilike(search)
            )
        )
    if category_id:
        query = query.filter_by(category_id=category_id)
    if available_only:
        query = query.filter(Book.available_copies > 0)

    sort_map = {
        'title': Book.title.asc(),
        'rating': Book.average_rating.desc(),
        'popular': Book.borrow_count.desc(),
        'year': Book.publication_year.desc(),
        'newest': Book.created_at.desc()
    }
    query = query.order_by(sort_map.get(sort, Book.title.asc()))

    paginated = query.paginate(page=page, per_page=per_page, error_out=False)
    return jsonify({
        'books': [b.to_dict() for b in paginated.items],
        'total': paginated.total,
        'pages': paginated.pages,
        'current_page': page,
        'has_next': paginated.has_next,
        'has_prev': paginated.has_prev
    }), 200


@books_bp.route('/<int:book_id>', methods=['GET'])
def get_book(book_id):
    """Get single book details with reviews"""
    book = Book.query.get_or_404(book_id)
    data = book.to_dict()
    reviews = [r.to_dict() for r in book.reviews.order_by(Review.created_at.desc()).limit(10)]
    data['reviews'] = reviews

    # Check if current user has this book issued or reserved
    if current_user.is_authenticated:
        active_txn = Transaction.query.filter_by(
            user_id=current_user.id, book_id=book_id
        ).filter(Transaction.status.in_(['issued', 'overdue'])).first()
        data['user_has_issued'] = bool(active_txn)

        active_res = Reservation.query.filter_by(
            user_id=current_user.id, book_id=book_id
        ).filter(Reservation.status.in_(['pending', 'ready'])).first()
        data['user_has_reserved'] = bool(active_res)

    return jsonify(book=data), 200


@books_bp.route('/', methods=['POST'])
@login_required
@admin_required
def add_book():
    """Add new book (admin only)"""
    data = request.get_json()
    if not data.get('title') or not data.get('author'):
        return jsonify({'error': 'Title and author are required'}), 400

    book = Book(
        isbn=data.get('isbn'),
        title=data['title'],
        author=data['author'],
        publisher=data.get('publisher'),
        category_id=data.get('category_id'),
        publication_year=data.get('publication_year'),
        edition=data.get('edition'),
        description=data.get('description'),
        total_copies=int(data.get('total_copies', 1)),
        available_copies=int(data.get('total_copies', 1)),
        location_shelf=data.get('location_shelf'),
        language=data.get('language', 'English'),
        pages=data.get('pages'),
        tags=data.get('tags', '')
    )
    db.session.add(book)
    db.session.commit()
    return jsonify({'message': 'Book added successfully', 'book': book.to_dict()}), 201


@books_bp.route('/<int:book_id>', methods=['PUT'])
@login_required
@admin_required
def update_book(book_id):
    """Update book details (admin only)"""
    book = Book.query.get_or_404(book_id)
    data = request.get_json()

    fields = ['isbn', 'title', 'author', 'publisher', 'category_id', 'publication_year',
              'edition', 'description', 'total_copies', 'location_shelf', 'language', 'pages', 'tags']
    for field in fields:
        if field in data:
            setattr(book, field, data[field])

    # Adjust available copies if total changed
    if 'total_copies' in data:
        issued = book.total_copies - book.available_copies
        book.available_copies = max(0, int(data['total_copies']) - issued)
        book.total_copies = int(data['total_copies'])

    db.session.commit()
    return jsonify({'message': 'Book updated', 'book': book.to_dict()}), 200


@books_bp.route('/<int:book_id>', methods=['DELETE'])
@login_required
@admin_required
def delete_book(book_id):
    """Delete a book (admin only)"""
    book = Book.query.get_or_404(book_id)
    active = Transaction.query.filter_by(book_id=book_id).filter(
        Transaction.status.in_(['issued', 'overdue'])).count()
    if active:
        return jsonify({'error': 'Cannot delete book with active issues'}), 400
    db.session.delete(book)
    db.session.commit()
    return jsonify({'message': 'Book deleted'}), 200


@books_bp.route('/categories', methods=['GET'])
def get_categories():
    """Get all book categories"""
    cats = Category.query.order_by(Category.name).all()
    return jsonify(categories=[c.to_dict() for c in cats]), 200


@books_bp.route('/<int:book_id>/review', methods=['POST'])
@login_required
def add_review(book_id):
    """Add or update book review"""
    book = Book.query.get_or_404(book_id)
    data = request.get_json()

    # User must have borrowed the book
    has_borrowed = Transaction.query.filter_by(
        user_id=current_user.id, book_id=book_id).first()
    if not has_borrowed:
        return jsonify({'error': 'You must borrow this book before reviewing it'}), 403

    review = Review.query.filter_by(user_id=current_user.id, book_id=book_id).first()
    if review:
        review.rating = data.get('rating', review.rating)
        review.review_text = data.get('review_text', review.review_text)
    else:
        review = Review(
            user_id=current_user.id,
            book_id=book_id,
            rating=data.get('rating'),
            review_text=data.get('review_text')
        )
        db.session.add(review)

    db.session.commit()
    book.update_rating()
    db.session.commit()
    return jsonify({'message': 'Review saved', 'review': review.to_dict()}), 200


@books_bp.route('/recommendations', methods=['GET'])
@login_required
def get_recommendations():
    """Get AI-powered book recommendations for current user"""
    engine = RecommendationEngine(db, Book, Transaction, Review)
    recs = engine.get_recommendations(current_user.id, n=8)
    trending = engine.get_trending(n=6)
    return jsonify(recommendations=recs, trending=trending), 200


# ─── Transaction Routes ───────────────────────────────────────────────────────

@transactions_bp.route('/issue', methods=['POST'])
@login_required
def issue_book():
    """Issue a book to a user"""
    data = request.get_json()
    book_id = data.get('book_id')
    user_id = data.get('user_id', current_user.id)

    # Admin can issue to any user; regular user can only issue to themselves
    if user_id != current_user.id and current_user.role != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403

    book = Book.query.get_or_404(book_id)
    from models import User
    user = User.query.get_or_404(user_id)

    # Checks
    if book.available_copies < 1:
        return jsonify({'error': 'Book not available. You can reserve it.'}), 400

    active_count = Transaction.query.filter_by(user_id=user_id).filter(
        Transaction.status.in_(['issued', 'overdue'])).count()
    if active_count >= current_app.config.get('MAX_BOOKS_PER_USER', 5):
        return jsonify({'error': f'Maximum book limit ({current_app.config.get("MAX_BOOKS_PER_USER", 5)}) reached'}), 400

    already_issued = Transaction.query.filter_by(user_id=user_id, book_id=book_id).filter(
        Transaction.status.in_(['issued', 'overdue'])).first()
    if already_issued:
        return jsonify({'error': 'You already have this book issued'}), 400

    unpaid_fine = user.total_fine
    if unpaid_fine > 0 and current_user.role != 'admin':
        return jsonify({'error': f'Please clear outstanding fine of ₹{unpaid_fine} before issuing new books'}), 400

    # Create transaction
    issue_days = current_app.config.get('ISSUE_DURATION_DAYS', 14)
    txn = Transaction(
        user_id=user_id,
        book_id=book_id,
        issue_date=date.today(),
        due_date=date.today() + timedelta(days=issue_days),
        issued_by=current_user.id
    )
    book.available_copies -= 1
    book.borrow_count += 1
    db.session.add(txn)
    db.session.commit()

    # Notify user
    notif = Notification(
        user_id=user_id,
        type='general',
        title='Book Issued Successfully',
        message=f'"{book.title}" issued. Due date: {txn.due_date}'
    )
    db.session.add(notif)
    db.session.commit()

    return jsonify({'message': 'Book issued successfully', 'transaction': txn.to_dict()}), 201


@transactions_bp.route('/return', methods=['POST'])
@login_required
def return_book():
    """Return an issued book"""
    data = request.get_json()
    transaction_id = data.get('transaction_id')

    txn = Transaction.query.get_or_404(transaction_id)
    if txn.status in ['returned', 'lost']:
        return jsonify({'error': 'Book already returned'}), 400
    if txn.user_id != current_user.id and current_user.role != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403

    # Calculate fine
    fine = txn.calculate_fine(current_app.config.get('FINE_PER_DAY', 5.0))
    txn.return_date = date.today()
    txn.status = 'returned'
    txn.fine_amount = fine
    txn.returned_by = current_user.id

    book = txn.book
    book.available_copies = min(book.available_copies + 1, book.total_copies)

    # Check if anyone is waiting for this book
    next_reservation = Reservation.query.filter_by(
        book_id=book.id, status='pending'
    ).order_by(Reservation.reservation_date.asc()).first()

    if next_reservation:
        next_reservation.status = 'ready'
        next_reservation.expiry_date = date.today() + timedelta(days=3)
        book.available_copies -= 1  # Reserve for waiting user
        try:
            email_service.send_reservation_ready(next_reservation.user, next_reservation)
        except Exception:
            pass
        notif = Notification(
            user_id=next_reservation.user_id,
            type='reservation_ready',
            title='Your Reserved Book is Available!',
            message=f'"{book.title}" is now available. Collect by {next_reservation.expiry_date}.'
        )
        db.session.add(notif)

    db.session.commit()

    return jsonify({
        'message': 'Book returned successfully',
        'fine_amount': fine,
        'transaction': txn.to_dict()
    }), 200


@transactions_bp.route('/renew', methods=['POST'])
@login_required
def renew_book():
    """Renew a book loan"""
    data = request.get_json()
    transaction_id = data.get('transaction_id')
    txn = Transaction.query.get_or_404(transaction_id)

    if txn.user_id != current_user.id and current_user.role != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    if txn.status != 'issued':
        return jsonify({'error': 'Can only renew active issues'}), 400
    if txn.renewed_count >= current_app.config.get('MAX_RENEWALS', 2):
        return jsonify({'error': f'Maximum renewals ({current_app.config.get("MAX_RENEWALS", 2)}) reached'}), 400

    # Check no one has reserved
    reserved = Reservation.query.filter_by(
        book_id=txn.book_id, status='pending').first()
    if reserved:
        return jsonify({'error': 'Book has pending reservations and cannot be renewed'}), 400

    issue_days = current_app.config.get('ISSUE_DURATION_DAYS', 14)
    txn.due_date = txn.due_date + timedelta(days=issue_days)
    txn.renewed_count += 1
    db.session.commit()

    return jsonify({'message': 'Book renewed successfully', 'transaction': txn.to_dict()}), 200


@transactions_bp.route('/my', methods=['GET'])
@login_required
def my_transactions():
    """Get current user's transactions"""
    status = request.args.get('status')
    query = Transaction.query.filter_by(user_id=current_user.id)
    if status:
        query = query.filter_by(status=status)
    txns = query.order_by(Transaction.created_at.desc()).all()
    return jsonify(transactions=[t.to_dict() for t in txns]), 200


@transactions_bp.route('/all', methods=['GET'])
@login_required
@admin_required
def all_transactions():
    """Get all transactions (admin)"""
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status')
    per_page = current_app.config.get('TRANSACTIONS_PER_PAGE', 20)

    query = Transaction.query
    if status:
        query = query.filter_by(status=status)
    paginated = query.order_by(Transaction.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False)

    return jsonify({
        'transactions': [t.to_dict() for t in paginated.items],
        'total': paginated.total,
        'pages': paginated.pages,
        'current_page': page
    }), 200


# ─── Reservation Routes ───────────────────────────────────────────────────────

@books_bp.route('/<int:book_id>/reserve', methods=['POST'])
@login_required
def reserve_book(book_id):
    """Reserve a book"""
    book = Book.query.get_or_404(book_id)

    existing = Reservation.query.filter_by(
        user_id=current_user.id, book_id=book_id
    ).filter(Reservation.status.in_(['pending', 'ready'])).first()
    if existing:
        return jsonify({'error': 'You already have a reservation for this book'}), 400

    if book.available_copies > 0:
        return jsonify({'error': 'Book is available! You can issue it directly.'}), 400

    queue = Reservation.query.filter_by(book_id=book_id, status='pending').count()
    res = Reservation(
        user_id=current_user.id,
        book_id=book_id,
        queue_position=queue + 1
    )
    db.session.add(res)
    db.session.commit()

    return jsonify({
        'message': f'Reserved successfully. You are #{queue + 1} in queue.',
        'reservation': res.to_dict()
    }), 201


@books_bp.route('/reservations/my', methods=['GET'])
@login_required
def my_reservations():
    """Get current user's reservations"""
    res = Reservation.query.filter_by(user_id=current_user.id).order_by(
        Reservation.reservation_date.desc()).all()
    return jsonify(reservations=[r.to_dict() for r in res]), 200


@books_bp.route('/reservations/<int:res_id>/cancel', methods=['POST'])
@login_required
def cancel_reservation(res_id):
    """Cancel a reservation"""
    res = Reservation.query.get_or_404(res_id)
    if res.user_id != current_user.id and current_user.role != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    res.status = 'cancelled'
    db.session.commit()
    return jsonify({'message': 'Reservation cancelled'}), 200
