"""
backend/routes/chatbot.py – Rule-based + AI chatbot
"""
import re
from datetime import date
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity, verify_jwt_in_request
from backend.app import db
from backend.models.book import Book, Transaction, Reservation
from backend.models.user import User

chatbot_bp = Blueprint('chatbot', __name__)

# ─── Intent patterns ─────────────────────────────────────────
INTENTS = [
    ('availability', r'\b(available|availability|have|stock|copies)\b'),
    ('due_date',     r'\b(due|return date|deadline|when.*return|return.*when)\b'),
    ('fine',         r'\b(fine|penalty|charge|overdue|pay)\b'),
    ('issue',        r'\b(issue|borrow|take|checkout|get a book)\b'),
    ('return',       r'\b(return|give back|bring back)\b'),
    ('reserve',      r'\b(reserve|reservation|hold|waiting)\b'),
    ('hours',        r'\b(hours|open|timing|schedule|when.*open)\b'),
    ('rules',        r'\b(rule|policy|policies|limit|how many|maximum)\b'),
    ('help',         r'\b(help|how|what can|guide|assist)\b'),
    ('greeting',     r'\b(hi|hello|hey|good morning|good afternoon|good evening)\b'),
    ('thanks',       r'\b(thank|thanks|thank you|thx)\b'),
]

RESPONSES = {
    'greeting': [
        "Hello! 👋 Welcome to CloudLib. How can I help you today?",
        "Hi there! I'm the CloudLib assistant. Ask me about books, due dates, fines, or library rules!"
    ],
    'thanks': [
        "You're welcome! Is there anything else I can help you with?",
        "Happy to help! Feel free to ask if you have more questions. 😊"
    ],
    'hours': (
        "📅 **Library Hours:**\n"
        "- Monday–Friday: 9:00 AM – 8:00 PM\n"
        "- Saturday: 10:00 AM – 6:00 PM\n"
        "- Sunday: Closed\n\n"
        "Online services (renewals, reservations) are available 24/7."
    ),
    'rules': (
        "📋 **Library Rules:**\n"
        "- Maximum **3 books** can be borrowed at once\n"
        "- Default loan period: **14 days**\n"
        "- Renewals: Up to **2 times** per book\n"
        "- Fine: **₹2 per day** overdue\n"
        "- Outstanding fines must be cleared before new issues\n"
        "- Reservation holds expire after **48 hours**"
    ),
    'issue': (
        "📚 **How to Borrow a Book:**\n"
        "1. Search for the book using the search bar\n"
        "2. Check availability (green badge = available)\n"
        "3. Visit the library counter with your ID\n"
        "4. Admin will issue it to your account\n\n"
        "You can borrow up to **3 books** at a time."
    ),
    'return': (
        "🔄 **How to Return a Book:**\n"
        "1. Bring the book to the library counter\n"
        "2. Admin will mark it as returned in the system\n"
        "3. Any overdue fines will be calculated automatically\n\n"
        "Please return books **before or on the due date** to avoid fines."
    ),
    'reserve': (
        "🔖 **How Reservations Work:**\n"
        "1. Find a book that's currently not available\n"
        "2. Click 'Reserve' – you'll be added to the queue\n"
        "3. When the book is returned, you'll get a notification\n"
        "4. You'll have **48 hours** to collect it\n\n"
        "You can check your reservations in your dashboard."
    ),
    'help': (
        "🤖 **I can help you with:**\n"
        "- 📖 Book availability & search\n"
        "- 📅 Due dates & renewals\n"
        "- 💰 Fines & payments\n"
        "- 📚 How to borrow/return books\n"
        "- 🔖 Reservations\n"
        "- ⏰ Library hours & rules\n\n"
        "Just type your question!"
    ),
}


def detect_intent(text: str):
    text_lower = text.lower()
    for intent, pattern in INTENTS:
        if re.search(pattern, text_lower):
            return intent
    return None


def extract_book_title(text: str):
    """Try to extract book title from query."""
    patterns = [
        r'(?:about|availability of|available|for|find|search|book)\s+["\']?([a-zA-Z0-9\s:,-]{3,80})["\']?',
        r'["\']([^"\']{3,60})["\']',
    ]
    for p in patterns:
        m = re.search(p, text, re.IGNORECASE)
        if m:
            return m.group(1).strip()
    return None


def extract_book_code_id(text: str):
    """Extract CloudLib display IDs like CLB-00012-the-alchemist."""
    m = re.search(r'\bCLB-(\d{1,5})(?:-[a-z0-9-]+)?\b', text or '', re.IGNORECASE)
    return int(m.group(1)) if m else None


def resolve_books(text: str):
    """Find books by unique code, numeric id, ISBN, or likely title."""
    code_id = extract_book_code_id(text)
    if code_id:
        book = Book.query.get(code_id)
        return [book] if book else [], f'CLB-{code_id:05d}'

    id_match = re.search(r'\b(?:id|book id|book number)\s*#?(\d{1,6})\b', text or '', re.IGNORECASE)
    if id_match:
        book = Book.query.get(int(id_match.group(1)))
        return [book] if book else [], f'#{id_match.group(1)}'

    isbn_match = re.search(r'\b(?:97[89][-\d ]{10,17}|[\dXx][-\dXx ]{8,15})\b', text or '')
    if isbn_match:
        isbn = re.sub(r'[^0-9Xx]', '', isbn_match.group(0)).upper()
        books = Book.query.filter(Book.isbn.ilike(f'%{isbn}%')).limit(5).all()
        if books:
            return books, isbn

    title = extract_book_title(text) or text
    cleanup = re.sub(
        r'\b(is|are|do you|have|available|availability|copies|stock|please|tell me|about|book|the)\b',
        ' ',
        title,
        flags=re.IGNORECASE,
    )
    query = re.sub(r'\s+', ' ', cleanup).strip(" ?.!'\"")
    if not query:
        return [], None
    like = f'%{query}%'
    books = Book.query.filter(
        db.or_(Book.title.ilike(like), Book.author.ilike(like), Book.isbn.ilike(like), Book.tags.ilike(like))
    ).limit(5).all()
    return books, query


def handle_availability(text: str, user_id=None):
    books, lookup = resolve_books(text)
    if not lookup:
        return "Please tell me the book title or unique ID. Example: *Is CLB-00012-the-alchemist available?*"
    if not books:
        return f"❌ I couldn't find any book matching **'{lookup}'**. Try the book name, ISBN, or unique ID."
    lines = [f"📚 Search results for **'{lookup}'**:\n"]
    for b in books:
        status = f"✅ {b.available_copies} cop{'y' if b.available_copies == 1 else 'ies'} available" if b.available_copies > 0 else "❌ Not available (you can reserve it)"
        lines.append(f"• **{b.title}** by {b.author} ({b.unique_code}) — {status}")
    return '\n'.join(lines)


def handle_due_date(user_id):
    if not user_id:
        return "Please log in to check your due dates."
    txs = Transaction.query.filter_by(user_id=user_id, status='issued').all()
    if not txs:
        txs = Transaction.query.filter_by(user_id=user_id, status='renewed').all()
    if not txs:
        return "✅ You have no books currently issued."
    lines = ["📅 **Your current loans:**\n"]
    today = date.today()
    for t in txs:
        delta = (t.due_date - today).days
        if delta < 0:
            urgency = f"⚠️ **{abs(delta)} days overdue!**"
        elif delta == 0:
            urgency = "⚠️ **Due TODAY!**"
        elif delta <= 2:
            urgency = f"🔴 Due in {delta} day{'s' if delta > 1 else ''}"
        else:
            urgency = f"🟢 Due in {delta} days"
        lines.append(f"• **{t.book.title}** – {urgency} ({t.due_date.strftime('%d %b %Y')})")
    return '\n'.join(lines)


def handle_fine(user_id):
    if not user_id:
        return "Please log in to check your fines."
    user = User.query.get(user_id)
    if not user:
        return "User not found."
    balance = float(user.fine_balance or 0)
    if balance == 0:
        return "✅ You have no outstanding fines. Great job!"
    return (
        f"💰 **Your fine balance: ₹{balance:.2f}**\n\n"
        "Please visit the library counter to pay your fines.\n"
        "Fines must be cleared before borrowing new books."
    )


@chatbot_bp.route('/message', methods=['POST'])
def chat():
    # Optional auth
    user_id = None
    try:
        verify_jwt_in_request(optional=True)
        from flask_jwt_extended import get_jwt_identity
        user_id = get_jwt_identity()
    except Exception:
        pass

    data = request.get_json()
    text = (data.get('message') or '').strip()
    if not text:
        return jsonify({'reply': "Please type a message!"}), 400

    # Log to DB
    session_id = data.get('session_id', 'anonymous')

    intent = detect_intent(text)
    reply  = None

    if intent == 'availability':
        reply = handle_availability(text, user_id)
    elif intent == 'due_date':
        reply = handle_due_date(user_id)
    elif intent == 'fine':
        reply = handle_fine(user_id)
    elif intent in RESPONSES:
        import random
        r = RESPONSES[intent]
        reply = random.choice(r) if isinstance(r, list) else r
    else:
        # Fallback: search for book title
        books, lookup = resolve_books(text)
        if books:
            reply = handle_availability(text, user_id)
        else:
            reply = (
                "🤔 I'm not sure I understood that. Here's what I can help with:\n\n"
                + RESPONSES['help']
            )

    # Save chat log
    try:
        from backend.models.book import db as _db
        from backend.app import db as appdb
        # Simple inline log
        appdb.session.execute(
            appdb.text(
                "INSERT INTO chatbot_logs (user_id, session_id, user_msg, bot_reply) "
                "VALUES (:uid, :sid, :umsg, :breply)"
            ),
            {'uid': user_id, 'sid': session_id, 'umsg': text, 'breply': reply}
        )
        appdb.session.commit()
    except Exception:
        pass

    return jsonify({'reply': reply}), 200
