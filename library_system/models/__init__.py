"""
models/__init__.py - SQLAlchemy ORM Models
"""
from datetime import datetime, date, timedelta
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()


class User(UserMixin, db.Model):
    """User model for both admins and library members"""
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.Enum('admin', 'user'), default='user')
    phone = db.Column(db.String(20))
    address = db.Column(db.Text)
    membership_date = db.Column(db.Date, default=date.today)
    is_active = db.Column(db.Boolean, default=True)
    profile_pic = db.Column(db.String(255), default='default.png')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    transactions = db.relationship('Transaction', foreign_keys='Transaction.user_id', backref='user', lazy='dynamic')
    reservations = db.relationship('Reservation', backref='user', lazy='dynamic')
    reviews = db.relationship('Review', backref='user', lazy='dynamic')
    notifications = db.relationship('Notification', backref='user', lazy='dynamic')
    chat_history = db.relationship('ChatHistory', backref='user', lazy='dynamic')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def active_transactions(self):
        return self.transactions.filter(Transaction.status.in_(['issued', 'overdue'])).all()

    @property
    def total_fine(self):
        total = db.session.query(db.func.sum(Transaction.fine_amount)).filter(
            Transaction.user_id == self.id,
            Transaction.fine_paid == False,
            Transaction.fine_amount > 0
        ).scalar()
        return float(total or 0)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'role': self.role,
            'phone': self.phone,
            'membership_date': str(self.membership_date),
            'is_active': self.is_active,
            'total_fine': self.total_fine,
            'active_books': len(self.active_transactions)
        }

    def __repr__(self):
        return f'<User {self.email}>'


class Category(db.Model):
    """Book category model"""
    __tablename__ = 'categories'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    books = db.relationship('Book', backref='category', lazy='dynamic')

    def to_dict(self):
        return {'id': self.id, 'name': self.name, 'description': self.description}


class Book(db.Model):
    """Book model"""
    __tablename__ = 'books'

    id = db.Column(db.Integer, primary_key=True)
    isbn = db.Column(db.String(20), unique=True)
    title = db.Column(db.String(255), nullable=False)
    author = db.Column(db.String(150), nullable=False)
    publisher = db.Column(db.String(150))
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=True)
    publication_year = db.Column(db.SmallInteger)
    edition = db.Column(db.String(20))
    description = db.Column(db.Text)
    total_copies = db.Column(db.Integer, default=1)
    available_copies = db.Column(db.Integer, default=1)
    cover_image = db.Column(db.String(255), default='default_book.png')
    location_shelf = db.Column(db.String(50))
    language = db.Column(db.String(50), default='English')
    pages = db.Column(db.Integer)
    tags = db.Column(db.String(500))
    average_rating = db.Column(db.Numeric(3, 2), default=0.00)
    borrow_count = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    transactions = db.relationship('Transaction', backref='book', lazy='dynamic')
    reservations = db.relationship('Reservation', backref='book', lazy='dynamic')
    reviews = db.relationship('Review', backref='book', lazy='dynamic')

    @property
    def is_available(self):
        return self.available_copies > 0

    def update_rating(self):
        avg = db.session.query(db.func.avg(Review.rating)).filter(
            Review.book_id == self.id).scalar()
        self.average_rating = round(float(avg or 0), 2)

    def to_dict(self):
        return {
            'id': self.id,
            'isbn': self.isbn,
            'title': self.title,
            'author': self.author,
            'publisher': self.publisher,
            'category': self.category.name if self.category else 'Uncategorized',
            'category_id': self.category_id,
            'publication_year': self.publication_year,
            'description': self.description,
            'total_copies': self.total_copies,
            'available_copies': self.available_copies,
            'cover_image': self.cover_image,
            'location_shelf': self.location_shelf,
            'language': self.language,
            'pages': self.pages,
            'tags': self.tags.split(',') if self.tags else [],
            'average_rating': float(self.average_rating or 0),
            'borrow_count': self.borrow_count,
            'is_available': self.is_available
        }

    def __repr__(self):
        return f'<Book {self.title}>'


class Transaction(db.Model):
    """Book issue/return transaction"""
    __tablename__ = 'transactions'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    book_id = db.Column(db.Integer, db.ForeignKey('books.id'), nullable=False)
    issue_date = db.Column(db.Date, default=date.today)
    due_date = db.Column(db.Date, nullable=False)
    return_date = db.Column(db.Date)
    status = db.Column(db.Enum('issued', 'returned', 'overdue', 'lost'), default='issued')
    fine_amount = db.Column(db.Numeric(8, 2), default=0.00)
    fine_paid = db.Column(db.Boolean, default=False)
    renewed_count = db.Column(db.Integer, default=0)
    notes = db.Column(db.Text)
    issued_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    returned_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def calculate_fine(self, fine_per_day=5.0):
        """Calculate fine based on overdue days"""
        check_date = self.return_date or date.today()
        if check_date > self.due_date:
            days_late = (check_date - self.due_date).days
            return round(days_late * fine_per_day, 2)
        return 0.0

    @property
    def days_remaining(self):
        if self.status in ['returned', 'lost']:
            return None
        delta = (self.due_date - date.today()).days
        return delta

    @property
    def is_overdue(self):
        return date.today() > self.due_date and self.status == 'issued'

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'user_name': self.user.name if self.user else '',
            'book_id': self.book_id,
            'book_title': self.book.title if self.book else '',
            'book_author': self.book.author if self.book else '',
            'issue_date': str(self.issue_date),
            'due_date': str(self.due_date),
            'return_date': str(self.return_date) if self.return_date else None,
            'status': self.status,
            'fine_amount': float(self.fine_amount or 0),
            'fine_paid': self.fine_paid,
            'renewed_count': self.renewed_count,
            'days_remaining': self.days_remaining
        }


class Reservation(db.Model):
    """Book reservation model"""
    __tablename__ = 'reservations'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    book_id = db.Column(db.Integer, db.ForeignKey('books.id'), nullable=False)
    reservation_date = db.Column(db.DateTime, default=datetime.utcnow)
    expiry_date = db.Column(db.Date)
    status = db.Column(db.Enum('pending', 'ready', 'fulfilled', 'cancelled', 'expired'), default='pending')
    notified = db.Column(db.Boolean, default=False)
    queue_position = db.Column(db.Integer, default=1)

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'user_name': self.user.name if self.user else '',
            'book_id': self.book_id,
            'book_title': self.book.title if self.book else '',
            'reservation_date': str(self.reservation_date),
            'expiry_date': str(self.expiry_date) if self.expiry_date else None,
            'status': self.status,
            'queue_position': self.queue_position
        }


class Review(db.Model):
    """Book review and rating"""
    __tablename__ = 'reviews'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    book_id = db.Column(db.Integer, db.ForeignKey('books.id'), nullable=False)
    rating = db.Column(db.Integer)
    review_text = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    __table_args__ = (db.UniqueConstraint('user_id', 'book_id', name='unique_review'),)

    def to_dict(self):
        return {
            'id': self.id,
            'user_name': self.user.name if self.user else 'Anonymous',
            'book_title': self.book.title if self.book else '',
            'rating': self.rating,
            'review_text': self.review_text,
            'created_at': str(self.created_at)
        }


class Notification(db.Model):
    """User notification"""
    __tablename__ = 'notifications'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    type = db.Column(db.Enum('due_reminder', 'overdue', 'reservation_ready', 'fine_warning', 'general'))
    title = db.Column(db.String(255), nullable=False)
    message = db.Column(db.Text, nullable=False)
    is_read = db.Column(db.Boolean, default=False)
    sent_email = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'type': self.type,
            'title': self.title,
            'message': self.message,
            'is_read': self.is_read,
            'created_at': str(self.created_at)
        }


class ChatHistory(db.Model):
    """Chatbot conversation history"""
    __tablename__ = 'chat_history'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    session_id = db.Column(db.String(100))
    role = db.Column(db.Enum('user', 'assistant'), nullable=False)
    message = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class RecurringIssue(db.Model):
    """Recurring book issue schedule"""
    __tablename__ = 'recurring_issues'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    book_id = db.Column(db.Integer, db.ForeignKey('books.id'), nullable=False)
    frequency = db.Column(db.Enum('weekly', 'monthly'), nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date)
    is_active = db.Column(db.Boolean, default=True)
    last_issued = db.Column(db.Date)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship('User', backref='recurring_issues')
    book = db.relationship('Book', backref='recurring_issues')


class FinePayment(db.Model):
    """Fine payment record"""
    __tablename__ = 'fine_payments'

    id = db.Column(db.Integer, primary_key=True)
    transaction_id = db.Column(db.Integer, db.ForeignKey('transactions.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    amount = db.Column(db.Numeric(8, 2), nullable=False)
    payment_method = db.Column(db.Enum('cash', 'online', 'waived'), default='cash')
    payment_date = db.Column(db.DateTime, default=datetime.utcnow)
    received_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    receipt_number = db.Column(db.String(50))

    transaction = db.relationship('Transaction', backref='payments')
    user = db.relationship('User', foreign_keys=[user_id], backref='fine_payments')
