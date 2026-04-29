"""
backend/routes/notifications.py
"""
from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from backend.app import db
from backend.models.book import Notification

notif_bp = Blueprint('notifications', __name__)

@notif_bp.route('', methods=['GET'])
@jwt_required()
def list_notifications():
    uid   = get_jwt_identity()
    notifs = (Notification.query
              .filter_by(user_id=uid)
              .order_by(Notification.created_at.desc())
              .limit(50).all())
    unread = Notification.query.filter_by(user_id=uid, is_read=False).count()
    return jsonify({'notifications': [n.to_dict() for n in notifs], 'unread': unread}), 200

@notif_bp.route('/mark-read', methods=['PUT'])
@jwt_required()
def mark_read():
    uid = int(get_jwt_identity())
    Notification.query.filter_by(user_id=uid, is_read=False).update({'is_read': True})
    db.session.commit()
    return jsonify({'message': 'All notifications marked as read'}), 200
