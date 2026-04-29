"""
backend/routes/reservations.py
"""
from datetime import datetime, timedelta
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from backend.app import db
from backend.models.book import Book, Reservation

res_bp = Blueprint('reservations', __name__)

@res_bp.route('', methods=['POST'])
@jwt_required()
def reserve():
    uid  = int(get_jwt_identity())
    data = request.get_json()
    book = Book.query.get_or_404(data.get('book_id'))

    # Prevent duplicate reservation
    exists = Reservation.query.filter_by(user_id=uid, book_id=book.id, status='pending').first()
    if exists:
        return jsonify({'error': 'Already reserved'}), 409

    res = Reservation(user_id=uid, book_id=book.id)
    db.session.add(res)
    db.session.commit()
    return jsonify({'message': 'Reservation placed', 'reservation': res.to_dict()}), 201

@res_bp.route('', methods=['GET'])
@jwt_required()
def list_reservations():
    uid    = get_jwt_identity()
    claims = get_jwt()
    query  = Reservation.query
    if claims.get('role') != 'admin':
        query = query.filter_by(user_id=uid)
    rsvs = query.order_by(Reservation.reserved_at.desc()).all()
    return jsonify({'reservations': [r.to_dict() for r in rsvs]}), 200

@res_bp.route('/<int:res_id>/cancel', methods=['PUT'])
@jwt_required()
def cancel_reservation(res_id):
    uid    = get_jwt_identity()
    claims = get_jwt()
    res    = Reservation.query.get_or_404(res_id)
    if claims.get('role') != 'admin' and res.user_id != uid:
        return jsonify({'error': 'Not authorised'}), 403
    res.status = 'cancelled'
    db.session.commit()
    return jsonify({'message': 'Reservation cancelled'}), 200
