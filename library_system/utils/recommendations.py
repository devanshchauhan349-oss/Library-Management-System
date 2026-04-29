"""
utils/recommendations.py - AI-based Book Recommendation Engine

Uses collaborative filtering + content-based filtering hybrid approach.
No external ML API needed - runs with scikit-learn locally.
"""
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.feature_extraction.text import TfidfVectorizer
from collections import defaultdict


class RecommendationEngine:
    """
    Hybrid recommendation system combining:
    1. Content-based filtering (book metadata similarity)
    2. Collaborative filtering (user borrowing patterns)
    3. Popularity-based fallback
    """

    def __init__(self, db, Book, Transaction, Review):
        self.db = db
        self.Book = Book
        self.Transaction = Transaction
        self.Review = Review

    def _get_content_matrix(self, books):
        """Build TF-IDF matrix from book metadata"""
        corpus = []
        for book in books:
            tags = book.tags or ''
            category = book.category.name if book.category else ''
            text = f"{book.title} {book.author} {category} {tags} {book.description or ''}"
            corpus.append(text.lower())
        if not corpus:
            return None, []
        vectorizer = TfidfVectorizer(stop_words='english', max_features=500)
        matrix = vectorizer.fit_transform(corpus)
        return matrix, books

    def content_based_recommend(self, book_id, n=6):
        """Recommend books similar to a given book using TF-IDF cosine similarity"""
        books = self.Book.query.all()
        if len(books) < 2:
            return []

        book_ids = [b.id for b in books]
        matrix, indexed_books = self._get_content_matrix(books)
        if matrix is None:
            return []

        try:
            target_idx = book_ids.index(book_id)
        except ValueError:
            return []

        sim_scores = cosine_similarity(matrix[target_idx], matrix).flatten()
        sim_scores[target_idx] = 0  # exclude itself
        top_indices = sim_scores.argsort()[::-1][:n]
        return [indexed_books[i].to_dict() for i in top_indices if sim_scores[i] > 0]

    def collaborative_recommend(self, user_id, n=6):
        """
        User-based collaborative filtering.
        Find users with similar borrowing history and recommend what they read.
        """
        # Build user-book interaction matrix
        all_transactions = self.Transaction.query.all()
        users = set()
        books = set()
        interactions = defaultdict(set)

        for t in all_transactions:
            interactions[t.user_id].add(t.book_id)
            users.add(t.user_id)
            books.add(t.book_id)

        if user_id not in interactions or len(users) < 2:
            return []

        user_list = list(users)
        book_list = list(books)
        user_idx = {u: i for i, u in enumerate(user_list)}
        book_idx = {b: i for i, b in enumerate(book_list)}

        # Binary interaction matrix
        matrix = np.zeros((len(user_list), len(book_list)))
        for uid, book_ids in interactions.items():
            for bid in book_ids:
                matrix[user_idx[uid]][book_idx[bid]] = 1

        target_idx = user_idx[user_id]
        sim_scores = cosine_similarity([matrix[target_idx]], matrix)[0]
        sim_scores[target_idx] = 0

        # Weighted sum of other users' book preferences
        weighted = np.dot(sim_scores, matrix)
        # Zero out books already read by user
        weighted[matrix[target_idx] == 1] = 0

        top_book_indices = weighted.argsort()[::-1][:n]
        recommended_book_ids = [book_list[i] for i in top_book_indices if weighted[i] > 0]

        books_out = []
        for bid in recommended_book_ids:
            book = self.Book.query.get(bid)
            if book:
                books_out.append(book.to_dict())
        return books_out

    def popularity_recommend(self, n=6, exclude_ids=None):
        """Recommend popular books as fallback"""
        exclude_ids = exclude_ids or []
        books = self.Book.query.filter(
            self.Book.id.notin_(exclude_ids)
        ).order_by(
            self.Book.borrow_count.desc(),
            self.Book.average_rating.desc()
        ).limit(n).all()
        return [b.to_dict() for b in books]

    def get_recommendations(self, user_id, n=8):
        """
        Main recommendation function - hybrid approach:
        1. Try collaborative filtering first
        2. Fill gaps with content-based on recently borrowed books
        3. Fall back to popularity
        """
        seen_ids = set()
        recommendations = []

        # Step 1: Collaborative filtering
        collab = self.collaborative_recommend(user_id, n=n)
        for book in collab:
            if book['id'] not in seen_ids:
                book['recommendation_reason'] = 'Users like you also read this'
                recommendations.append(book)
                seen_ids.add(book['id'])

        # Step 2: Content-based from last borrowed book
        if len(recommendations) < n:
            last_txn = self.Transaction.query.filter_by(user_id=user_id).order_by(
                self.Transaction.issue_date.desc()).first()
            if last_txn:
                content = self.content_based_recommend(last_txn.book_id, n=n)
                for book in content:
                    if book['id'] not in seen_ids and len(recommendations) < n:
                        book['recommendation_reason'] = f'Similar to "{last_txn.book.title}"'
                        recommendations.append(book)
                        seen_ids.add(book['id'])

        # Step 3: Popularity fallback
        if len(recommendations) < n:
            popular = self.popularity_recommend(n=n, exclude_ids=list(seen_ids))
            for book in popular:
                if book['id'] not in seen_ids and len(recommendations) < n:
                    book['recommendation_reason'] = 'Trending in our library'
                    recommendations.append(book)
                    seen_ids.add(book['id'])

        return recommendations[:n]

    def get_trending(self, n=6):
        """Get trending books this month"""
        from datetime import date, timedelta
        from sqlalchemy import func
        month_ago = date.today() - timedelta(days=30)
        
        trending = self.db.session.query(
            self.Book,
            func.count(self.Transaction.id).label('recent_borrows')
        ).join(
            self.Transaction, self.Transaction.book_id == self.Book.id
        ).filter(
            self.Transaction.issue_date >= month_ago
        ).group_by(self.Book.id).order_by(
            func.count(self.Transaction.id).desc()
        ).limit(n).all()

        result = []
        for book, count in trending:
            d = book.to_dict()
            d['recent_borrows'] = count
            result.append(d)
        return result
