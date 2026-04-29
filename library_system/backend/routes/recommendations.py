"""
backend/routes/recommendations.py
AI-based book recommendations using collaborative + content-based filtering
"""
from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from backend.app import db
from backend.models.book import Book, Transaction, Review

rec_bp = Blueprint('recommendations', __name__)


# ─── CONTENT-BASED: tags / category ──────────────────────────
def content_based(user_id: int, limit: int = 6):
    """Recommend books based on categories/tags of books the user has borrowed."""
    # Books user already has / had
    borrowed_ids = [t.book_id for t in
                    Transaction.query.filter_by(user_id=user_id)
                    .with_entities(Transaction.book_id).all()]

    if not borrowed_ids:
        # Cold start: return top-rated books
        top = (Book.query
               .filter(Book.available_copies > 0)
               .order_by(Book.rating.desc(), Book.borrow_count.desc())
               .limit(limit).all())
        return top

    # Gather category ids from borrowed books
    cat_ids = [b.category_id for b in
               Book.query.filter(Book.id.in_(borrowed_ids))
               .with_entities(Book.category_id).all()
               if b.category_id]

    if not cat_ids:
        return []

    # Most frequent category
    from collections import Counter
    fav_cat = Counter(cat_ids).most_common(1)[0][0]

    recs = (Book.query
            .filter(Book.category_id == fav_cat,
                    Book.id.notin_(borrowed_ids))
            .order_by(Book.rating.desc())
            .limit(limit).all())
    return recs


# ─── COLLABORATIVE: users with similar taste ─────────────────
def collaborative(user_id: int, limit: int = 6):
    """Simple user-based collaborative filtering."""
    try:
        import pandas as pd
        from sklearn.metrics.pairwise import cosine_similarity

        # Build user-book matrix from transactions
        rows = db.session.execute(
            db.text("SELECT user_id, book_id, 1 as val FROM transactions")
        ).fetchall()

        if not rows:
            return []

        df = pd.DataFrame(rows, columns=['user_id', 'book_id', 'val'])
        matrix = df.pivot_table(index='user_id', columns='book_id',
                                 values='val', fill_value=0)

        if user_id not in matrix.index:
            return []

        sim = cosine_similarity(matrix)
        sim_df = pd.DataFrame(sim, index=matrix.index, columns=matrix.index)

        # Top 5 similar users
        similar_users = (sim_df[user_id]
                         .drop(user_id, errors='ignore')
                         .nlargest(5).index.tolist())

        # Books those users borrowed but current user hasn't
        user_books = set(matrix.columns[matrix.loc[user_id] > 0].tolist())
        candidate_ids = set()
        for su in similar_users:
            if su in matrix.index:
                su_books = set(matrix.columns[matrix.loc[su] > 0].tolist())
                candidate_ids.update(su_books - user_books)

        if not candidate_ids:
            return []

        recs = (Book.query
                .filter(Book.id.in_(list(candidate_ids)),
                        Book.available_copies > 0)
                .order_by(Book.rating.desc())
                .limit(limit).all())
        return recs

    except ImportError:
        return []
    except Exception:
        return []


# ─── ENDPOINT ────────────────────────────────────────────────
@rec_bp.route('', methods=['GET'])
@jwt_required()
def get_recommendations():
    user_id = get_jwt_identity()

    # Try collaborative first, fall back to content-based
    recs = collaborative(user_id, limit=6)
    source = 'collaborative'

    if len(recs) < 3:
        recs = content_based(user_id, limit=8)
        source = 'content-based'

    # Deduplicate
    seen = set()
    unique_recs = []
    for b in recs:
        if b.id not in seen:
            seen.add(b.id)
            unique_recs.append(b)

    return jsonify({
        'recommendations': [b.to_dict() for b in unique_recs[:8]],
        'source': source,
    }), 200


# ─── TRENDING (no auth needed) ───────────────────────────────
@rec_bp.route('/trending', methods=['GET'])
def trending():
    books = (Book.query
             .filter(Book.available_copies > 0)
             .order_by(Book.borrow_count.desc(), Book.rating.desc())
             .limit(8).all())
    return jsonify({'trending': [b.to_dict() for b in books]}), 200
