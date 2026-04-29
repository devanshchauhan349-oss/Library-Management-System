"""
backend/routes/books.py – Book CRUD and search routes
"""
import re
import requests
from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from backend.app import db
from backend.models.book import Book, Category, Review

books_bp = Blueprint('books', __name__)


def admin_required():
    claims = get_jwt()
    return claims.get('role') == 'admin'


def _book_code_id(text):
    match = re.search(r'\bCLB-(\d{1,5})(?:-[a-z0-9-]+)?\b', text or '', re.IGNORECASE)
    return int(match.group(1)) if match else None


def _best_openlibrary_doc(query, docs):
    candidates = docs[:12]
    if not candidates:
        return None
    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics.pairwise import cosine_similarity

        def doc_text(doc):
            return ' '.join([
                doc.get('title') or '',
                ' '.join(doc.get('author_name') or []),
                ' '.join(doc.get('subject') or [])[:500],
            ])

        corpus = [query] + [doc_text(doc) for doc in candidates]
        matrix = TfidfVectorizer(stop_words='english').fit_transform(corpus)
        scores = cosine_similarity(matrix[0:1], matrix[1:]).flatten()
        return candidates[int(scores.argmax())]
    except Exception:
        return candidates[0]


def _category_for_subject(subjects):
    subjects_text = ' '.join(subjects or []).lower()
    category_rules = {
        'Science': ['science', 'physics', 'chemistry', 'biology', 'mathematics'],
        'Technology': ['technology', 'computer', 'programming', 'software', 'engineering'],
        'History': ['history', 'historical', 'war', 'civilization'],
        'Biography': ['biography', 'memoir', 'autobiography'],
        'Self-Help': ['self-help', 'productivity', 'motivation', 'personal development'],
        'Children': ['children', 'juvenile', 'kids'],
        'Philosophy': ['philosophy', 'ethics'],
        'Non-Fiction': ['nonfiction', 'non-fiction', 'business', 'education'],
    }
    for name, keywords in category_rules.items():
        if any(keyword in subjects_text for keyword in keywords):
            return Category.query.filter(Category.name.ilike(name)).first()
    return Category.query.filter(Category.name.ilike('Fiction')).first()


def _first_isbn(doc):
    for isbn in doc.get('isbn') or []:
        cleaned = re.sub(r'[^0-9Xx]', '', isbn)
        if len(cleaned) in (10, 13):
            return cleaned.upper()
    return None


# ─── LIST / SEARCH ───────────────────────────────────────────
@books_bp.route('', methods=['GET'])
def list_books():
    q        = request.args.get('q', '').strip()
    cat_id   = request.args.get('category')
    avail    = request.args.get('available')
    page     = int(request.args.get('page', 1))
    per_page = int(request.args.get('per_page', 20))

    query = Book.query
    if q:
        code_id = _book_code_id(q)
        if code_id:
            query = query.filter(Book.id == code_id)
        else:
            like = f'%{q}%'
            query = query.filter(
                db.or_(Book.title.ilike(like), Book.author.ilike(like),
                       Book.isbn.ilike(like),  Book.tags.ilike(like))
            )
    if cat_id:
        query = query.filter_by(category_id=int(cat_id))
    if avail == '1':
        query = query.filter(Book.available_copies > 0)

    paginated = query.order_by(Book.title).paginate(page=page, per_page=per_page, error_out=False)
    return jsonify({
        'books':    [b.to_dict() for b in paginated.items],
        'total':    paginated.total,
        'pages':    paginated.pages,
        'page':     page,
        'per_page': per_page,
    }), 200


# ─── GET SINGLE BOOK ─────────────────────────────────────────
@books_bp.route('/<int:book_id>', methods=['GET'])
def get_book(book_id):
    book    = Book.query.get_or_404(book_id)
    reviews = [r.to_dict() for r in book.reviews.order_by(db.text('created_at DESC')).limit(10)]
    data    = book.to_dict()
    data['reviews'] = reviews
    return jsonify({'book': data}), 200


# ─── ADD BOOK (admin) ────────────────────────────────────────
@books_bp.route('', methods=['POST'])
@jwt_required()
def add_book():
    if not admin_required():
        return jsonify({'error': 'Admin access required'}), 403
    data = request.get_json()
    if not data.get('title') or not data.get('author'):
        return jsonify({'error': 'title and author are required'}), 400

    copies = int(data.get('total_copies', 1))
    book = Book(
        isbn             = data.get('isbn'),
        title            = data['title'].strip(),
        author           = data['author'].strip(),
        publisher        = data.get('publisher'),
        category_id      = data.get('category_id'),
        year_published   = data.get('year_published'),
        total_copies     = copies,
        available_copies = copies,
        cover_image      = data.get('cover_image'),
        description      = data.get('description'),
        tags             = data.get('tags'),
        language         = data.get('language', 'English'),
        pages            = data.get('pages'),
    )
    db.session.add(book)
    db.session.commit()
    return jsonify({'message': 'Book added', 'book': book.to_dict()}), 201


@books_bp.route('/import-web', methods=['POST'])
@jwt_required()
def import_book_from_web():
    if not admin_required():
        return jsonify({'error': 'Admin access required'}), 403
    data = request.get_json() or {}
    search = (data.get('query') or data.get('title') or '').strip()
    copies = max(1, int(data.get('total_copies') or 1))
    if not search:
        return jsonify({'error': 'Enter a book title, author, or ISBN to fetch'}), 400

    try:
        res = requests.get(
            'https://openlibrary.org/search.json',
            params={'q': search, 'limit': 12},
            timeout=12,
        )
        res.raise_for_status()
        docs = res.json().get('docs') or []
    except requests.RequestException:
        return jsonify({'error': 'Could not fetch book data from the web right now'}), 502

    doc = _best_openlibrary_doc(search, docs)
    if not doc:
        return jsonify({'error': f'No web result found for "{search}"'}), 404

    isbn = _first_isbn(doc)
    if isbn:
        existing = Book.query.filter_by(isbn=isbn).first()
        if existing:
            return jsonify({
                'message': 'Book already exists in the catalogue',
                'book': existing.to_dict(),
                'created': False,
            }), 200

    title = (doc.get('title') or search).strip()
    authors = ', '.join(doc.get('author_name') or ['Unknown Author'])
    subjects = doc.get('subject') or []
    category = _category_for_subject(subjects)
    cover_i = doc.get('cover_i')
    publish_year = doc.get('first_publish_year')
    pages = doc.get('number_of_pages_median')

    book = Book(
        isbn=isbn,
        title=title,
        author=authors[:255],
        publisher=', '.join((doc.get('publisher') or [])[:2]) or None,
        category_id=category.id if category else None,
        year_published=publish_year if isinstance(publish_year, int) else None,
        total_copies=copies,
        available_copies=copies,
        cover_image=f'https://covers.openlibrary.org/b/id/{cover_i}-L.jpg' if cover_i else None,
        description=f'Imported from Open Library. Web match for: {search}',
        tags=', '.join(subjects[:8])[:500],
        language=(doc.get('language') or ['eng'])[0],
        pages=pages if isinstance(pages, int) else None,
    )
    db.session.add(book)
    db.session.commit()
    return jsonify({'message': 'Book imported from web', 'book': book.to_dict(), 'created': True}), 201


@books_bp.route('/bulk-add-popular', methods=['POST'])
@jwt_required()
def bulk_add_popular_books():
    if not admin_required():
        return jsonify({'error': 'Admin access required'}), 403
    data = request.get_json() or {}
    count = min(50, max(1, int(data.get('count') or 10)))
    
    try:
        # Get popular books from Open Library
        res = requests.get(
            'https://openlibrary.org/trending/daily.json',
            params={'limit': count * 2},  # Get more to account for duplicates
            timeout=15,
        )
        res.raise_for_status()
        trending = res.json().get('works') or []
    except requests.RequestException:
        return jsonify({'error': 'Could not fetch popular books from the web right now'}), 502

    added = []
    skipped = []
    
    for work in trending[:count]:
        try:
            # Get detailed book info
            work_key = work.get('key')
            if not work_key:
                continue
                
            detail_res = requests.get(
                f'https://openlibrary.org{work_key}.json',
                timeout=10,
            )
            detail_res.raise_for_status()
            doc = detail_res.json()
            
            # Extract book data
            title = (doc.get('title') or 'Unknown Title').strip()
            authors = doc.get('authors') or []
            author_names = []
            for author_ref in authors[:3]:  # Limit to 3 authors
                if isinstance(author_ref, dict) and 'key' in author_ref:
                    try:
                        author_res = requests.get(
                            f'https://openlibrary.org{author_ref["key"]}.json',
                            timeout=5,
                        )
                        author_res.raise_for_status()
                        author_data = author_res.json()
                        author_names.append(author_data.get('name', 'Unknown Author'))
                    except:
                        continue
                elif isinstance(author_ref, str):
                    author_names.append(author_ref)
            
            if not author_names:
                author_names = ['Unknown Author']
            
            author_str = ', '.join(author_names[:3])
            
            # Check for ISBN
            isbn = _first_isbn(doc)
            if isbn:
                existing = Book.query.filter_by(isbn=isbn).first()
                if existing:
                    skipped.append(title)
                    continue
            
            # Get subjects for category
            subjects = doc.get('subjects') or []
            category = _category_for_subject(subjects)
            
            # Get cover and other details
            covers = doc.get('covers') or []
            cover_id = covers[0] if covers else None
            publish_year = doc.get('first_publish_date')
            if publish_year and len(publish_year) >= 4:
                try:
                    publish_year = int(publish_year[:4])
                except:
                    publish_year = None
            pages = doc.get('number_of_pages')
            
            # Create book
            book = Book(
                isbn=isbn,
                title=title[:255],
                author=author_str[:255],
                publisher=None,  # Popular books often don't have publisher info
                category_id=category.id if category else None,
                year_published=publish_year if isinstance(publish_year, int) else None,
                total_copies=1,  # Default to 1 copy for bulk import
                available_copies=1,
                cover_image=f'https://covers.openlibrary.org/b/id/{cover_id}-L.jpg' if cover_id else None,
                description=f'Popular book imported from Open Library trending list.',
                tags=', '.join(subjects[:8])[:500] if subjects else None,
                language=(doc.get('languages') or [{}])[0].get('key', 'eng').replace('/languages/', ''),
                pages=pages if isinstance(pages, int) else None,
            )
            db.session.add(book)
            added.append(title)
            
        except Exception as e:
            current_app.logger.warning(f"Failed to import book {work.get('title', 'unknown')}: {e}")
            continue
    
    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Database error during bulk import: {str(e)}'}), 500
    
    return jsonify({
        'message': f'Successfully added {len(added)} popular books',
        'added': added,
        'skipped': skipped,
        'total_requested': count,
    }), 200


# ─── UPDATE BOOK (admin) ──────────────────────────────────────
@books_bp.route('/<int:book_id>', methods=['PUT'])
@jwt_required()
def update_book(book_id):
    if not admin_required():
        return jsonify({'error': 'Admin access required'}), 403
    book = Book.query.get_or_404(book_id)
    data = request.get_json()

    fields = ['isbn','title','author','publisher','category_id','year_published',
              'cover_image','description','tags','language','pages']
    for f in fields:
        if f in data:
            setattr(book, f, data[f])

    if 'total_copies' in data:
        diff = int(data['total_copies']) - book.total_copies
        book.total_copies     = int(data['total_copies'])
        book.available_copies = max(0, book.available_copies + diff)

    db.session.commit()
    return jsonify({'message': 'Book updated', 'book': book.to_dict()}), 200


# ─── DELETE BOOK (admin) ─────────────────────────────────────
@books_bp.route('/<int:book_id>', methods=['DELETE'])
@jwt_required()
def delete_book(book_id):
    if not admin_required():
        return jsonify({'error': 'Admin access required'}), 403
    book = Book.query.get_or_404(book_id)
    if book.transactions.filter_by(status='issued').count():
        return jsonify({'error': 'Cannot delete – book has active issues'}), 409
    db.session.delete(book)
    db.session.commit()
    return jsonify({'message': 'Book deleted'}), 200


# ─── CATEGORIES ──────────────────────────────────────────────
@books_bp.route('/categories', methods=['GET'])
def get_categories():
    cats = Category.query.order_by(Category.name).all()
    return jsonify({'categories': [c.to_dict() for c in cats]}), 200


# ─── ADD REVIEW ──────────────────────────────────────────────
@books_bp.route('/<int:book_id>/reviews', methods=['POST'])
@jwt_required()
def add_review(book_id):
    uid  = int(get_jwt_identity())
    book = Book.query.get_or_404(book_id)
    data = request.get_json()

    if not 1 <= int(data.get('rating', 0)) <= 5:
        return jsonify({'error': 'Rating must be 1-5'}), 400

    existing = Review.query.filter_by(user_id=uid, book_id=book_id).first()
    if existing:
        existing.rating = data['rating']
        existing.review = data.get('review', existing.review)
    else:
        rev = Review(user_id=uid, book_id=book_id,
                     rating=data['rating'], review=data.get('review'))
        db.session.add(rev)

    # Update average rating
    db.session.flush()
    avg = db.session.query(db.func.avg(Review.rating)).filter_by(book_id=book_id).scalar()
    book.rating = round(float(avg or 0), 2)
    db.session.commit()
    return jsonify({'message': 'Review saved'}), 200
