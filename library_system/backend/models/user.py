"""
backend/models/user.py – SQLAlchemy User model
"""
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from backend.app import db


class User(db.Model):
    __tablename__ = 'users'

    id            = db.Column(db.Integer, primary_key=True)
    name          = db.Column(db.String(120), nullable=False)
    email         = db.Column(db.String(180), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role          = db.Column(db.Enum('admin', 'user'), default='user')
    phone         = db.Column(db.String(20))
    address       = db.Column(db.Text)
    avatar        = db.Column(db.String(255))
    is_active     = db.Column(db.Boolean, default=True)
    fine_balance  = db.Column(db.Numeric(8, 2), default=0.00)
    created_at    = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at    = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    transactions  = db.relationship('Transaction',   foreign_keys='Transaction.user_id',  back_populates='user', lazy='dynamic')
    reservations  = db.relationship('Reservation',   back_populates='user',  lazy='dynamic')
    reviews       = db.relationship('Review',        back_populates='user',  lazy='dynamic')
    notifications = db.relationship('Notification',  back_populates='user',  lazy='dynamic')

    def set_password(self, password: str):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def active_borrow_count(self) -> int:
        return self.transactions.filter_by(status='issued').count()

    def to_dict(self, include_sensitive=False) -> dict:
        data = {
            'id':           self.id,
            'name':         self.name,
            'email':        self.email,
            'role':         self.role,
            'phone':        self.phone,
            'address':      self.address,
            'avatar':       self.avatar,
            'is_active':    self.is_active,
            'fine_balance': float(self.fine_balance or 0),
            'created_at':   self.created_at.isoformat() if self.created_at else None,
        }
        return data

    def __repr__(self):
        return f'<User {self.email}>'
