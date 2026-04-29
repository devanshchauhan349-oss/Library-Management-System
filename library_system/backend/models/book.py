"""
backend/models/book.py – Book and related models
"""
import re
from datetime import datetime, date
from backend.app import db


class Category(db.Model):
    __tablename__ = 'categories'
    id          = db.Column(db.Integer, primary_key=True)
    name        = db.Column(db.String(100), unique=True, nullable=False)
    description = db.Column(db.Text)
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)
    books       = db.relationship('Book', back_populates='category', lazy='dynamic')

    def to_dict(self):
        return {'id': self.id, 'name': self.name, 'description': self.description}


class Book(db.Model):
    __tablename__ = 'books'

    id               = db.Column(db.Integer, primary_key=True)
    isbn             = db.Column(db.String(20), unique=True)
    title            = db.Column(db.String(255), nullable=False)
    author           = db.Column(db.String(255), nullable=False)
    publisher        = db.Column(db.String(255))
    category_id      = db.Column(db.Integer, db.ForeignKey('categories.id', ondelete='SET NULL'))
    year_published   = db.Column(db.SmallInteger)
    total_copies     = db.Column(db.Integer, default=1)
    available_copies = db.Column(db.Integer, default=1)
    cover_image      = db.Column(db.String(255))
    description      = db.Column(db.Text)
    tags             = db.Column(db.String(500))
    language         = db.Column(db.String(50), default='English')
    pages            = db.Column(db.Integer)
    rating           = db.Column(db.Numeric(3, 2), default=0.00)
    borrow_count     = db.Column(db.Integer, default=0)
    created_at       = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    category     = db.relationship('Category',    back_populates='books')
    transactions = db.relationship('Transaction', back_populates='book', lazy='dynamic')
    reservations = db.relationship('Reservation', back_populates='book', lazy='dynamic')
    reviews      = db.relationship('Review',      back_populates='book', lazy='dynamic')

    def is_available(self) -> bool:
        return self.available_copies > 0

    @property
    def unique_code(self) -> str:
        slug = re.sub(r'[^a-z0-9]+', '-', (self.title or '').lower()).strip('-')[:28]
        return f"CLB-{self.id:05d}-{slug or 'book'}" if self.id else "CLB-NEW-book"

    def to_dict(self) -> dict:
        return {
            'id':               self.id,
            'unique_id':        self.unique_code,
            'isbn':             self.isbn,
            'title':            self.title,
            'author':           self.author,
            'publisher':        self.publisher,
            'category':         self.category.to_dict() if self.category else None,
            'year_published':   self.year_published,
            'total_copies':     self.total_copies,
            'available_copies': self.available_copies,
            'cover_image':      self.cover_image,
            'description':      self.description,
            'tags':             self.tags,
            'language':         self.language,
            'pages':            self.pages,
            'rating':           float(self.rating or 0),
            'borrow_count':     self.borrow_count,
            'is_available':     self.is_available(),
            'created_at':       self.created_at.isoformat() if self.created_at else None,
        }

    def __repr__(self):
        return f'<Book {self.title}>'


class Transaction(db.Model):
    __tablename__ = 'transactions'

    id            = db.Column(db.Integer, primary_key=True)
    user_id       = db.Column(db.Integer, db.ForeignKey('users.id',  ondelete='CASCADE'), nullable=False)
    book_id       = db.Column(db.Integer, db.ForeignKey('books.id',  ondelete='CASCADE'), nullable=False)
    issue_date    = db.Column(db.Date, nullable=False, default=date.today)
    due_date      = db.Column(db.Date, nullable=False)
    return_date   = db.Column(db.Date)
    # ✅ 'requested' added so users can request books before admin approves
    status        = db.Column(db.Enum('requested', 'issued', 'returned', 'overdue', 'renewed'), default='issued')
    fine_amount   = db.Column(db.Numeric(8, 2), default=0.00)
    fine_paid     = db.Column(db.Boolean, default=False)
    renewed_count = db.Column(db.Integer, default=0)
    notes         = db.Column(db.Text)
    issued_by     = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'))
    created_at    = db.Column(db.DateTime, default=datetime.utcnow)

    user   = db.relationship('User', foreign_keys=[user_id], back_populates='transactions')
    book   = db.relationship('Book', back_populates='transactions')
    issuer = db.relationship('User', foreign_keys=[issued_by])

    def days_overdue(self) -> int:
        if self.return_date:
            cmp = self.return_date
        else:
            cmp = date.today()
        delta = (cmp - self.due_date).days
        return max(0, delta)

    def calc_fine(self, rate: float = 2.0) -> float:
        return self.days_overdue() * rate

    def to_dict(self) -> dict:
        return {
            'id':            self.id,
            'user_id':       self.user_id,
            'user_name':     self.user.name   if self.user  else None,
            'book_id':       self.book_id,
            'book_title':    self.book.title  if self.book  else None,
            'book_author':   self.book.author if self.book  else None,
            'issue_date':    self.issue_date.isoformat()   if self.issue_date   else None,
            'due_date':      self.due_date.isoformat()     if self.due_date     else None,
            'return_date':   self.return_date.isoformat()  if self.return_date  else None,
            'status':        self.status,
            'fine_amount':   float(self.fine_amount or 0),
            'fine_paid':     self.fine_paid,
            'renewed_count': self.renewed_count,
            'days_overdue':  self.days_overdue(),
            'created_at':    self.created_at.isoformat()   if self.created_at   else None,
        }


class Reservation(db.Model):
    __tablename__ = 'reservations'

    id          = db.Column(db.Integer, primary_key=True)
    user_id     = db.Column(db.Integer, db.ForeignKey('users.id',  ondelete='CASCADE'), nullable=False)
    book_id     = db.Column(db.Integer, db.ForeignKey('books.id',  ondelete='CASCADE'), nullable=False)
    reserved_at = db.Column(db.DateTime, default=datetime.utcnow)
    expires_at  = db.Column(db.DateTime)
    status      = db.Column(db.Enum('pending', 'ready', 'cancelled', 'fulfilled'), default='pending')
    notified    = db.Column(db.Boolean, default=False)

    user = db.relationship('User', back_populates='reservations')
    book = db.relationship('Book', back_populates='reservations')

    def to_dict(self):
        return {
            'id':          self.id,
            'user_id':     self.user_id,
            'user_name':   self.user.name  if self.user  else None,
            'book_id':     self.book_id,
            'book_title':  self.book.title if self.book  else None,
            'reserved_at': self.reserved_at.isoformat() if self.reserved_at else None,
            'expires_at':  self.expires_at.isoformat()  if self.expires_at  else None,
            'status':      self.status,
        }


class Review(db.Model):
    __tablename__ = 'reviews'

    id         = db.Column(db.Integer, primary_key=True)
    user_id    = db.Column(db.Integer, db.ForeignKey('users.id',  ondelete='CASCADE'), nullable=False)
    book_id    = db.Column(db.Integer, db.ForeignKey('books.id',  ondelete='CASCADE'), nullable=False)
    rating     = db.Column(db.SmallInteger, nullable=False)
    review     = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship('User', back_populates='reviews')
    book = db.relationship('Book', back_populates='reviews')

    def to_dict(self):
        return {
            'id':         self.id,
            'user_id':    self.user_id,
            'user_name':  self.user.name if self.user else None,
            'book_id':    self.book_id,
            'rating':     self.rating,
            'review':     self.review,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class Notification(db.Model):
    __tablename__ = 'notifications'

    id         = db.Column(db.Integer, primary_key=True)
    user_id    = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    type       = db.Column(db.Enum('due_reminder', 'overdue', 'reservation', 'fine', 'general'), nullable=False)
    title      = db.Column(db.String(255))
    message    = db.Column(db.Text, nullable=False)
    is_read    = db.Column(db.Boolean, default=False)
    sent_email = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship('User', back_populates='notifications')

    def to_dict(self):
        return {
            'id':         self.id,
            'type':       self.type,
            'title':      self.title,
            'message':    self.message,
            'is_read':    self.is_read,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
