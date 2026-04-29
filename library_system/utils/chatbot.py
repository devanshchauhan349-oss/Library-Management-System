"""
utils/chatbot.py - AI Chatbot powered by Anthropic Claude API
Falls back to rule-based responses if API key is not configured.
"""
import os
import re
from datetime import date


SYSTEM_PROMPT = """You are LibBot, a helpful AI assistant for a Cloud-Based Library Management System called CloudLib.

You help users with:
- Finding and searching for books
- Understanding the book issue/return process (14-day loan period)
- Explaining reservation procedures
- Answering questions about fines (₹5 per day overdue)
- Membership and account questions
- Reading recommendations
- Library policies and hours

Key library policies:
- Members can borrow up to 5 books at a time
- Loan period: 14 days, renewable up to 2 times
- Fine: ₹5 per day for overdue books
- Reservations held for 3 days once book is available
- To issue a book: login → search → click "Issue Book"
- To return: go to "My Books" → click "Return"
- To reserve: search for book → click "Reserve" if unavailable

Be friendly, concise, and helpful. If you don't know something specific about the user's account, 
ask them to check their dashboard or contact the library desk. Always respond in 2-4 sentences max
unless the user needs a detailed step-by-step guide."""


class LibraryChatbot:
    """
    AI chatbot for library queries.
    Uses Anthropic API if available, falls back to rule-based system.
    """

    def __init__(self, api_key=None):
        self.api_key = api_key or os.environ.get('ANTHROPIC_API_KEY')
        self.use_ai = bool(self.api_key)
        # Rule-based fallback patterns
        self.rules = self._build_rules()

    def _build_rules(self):
        """Build rule-based response patterns for fallback"""
        return [
            (r'(issue|borrow|take|get)\s+(a\s+)?book', 
             "To issue a book: 1) Search for it, 2) Click 'Issue Book' on the book page. "
             "You can borrow up to 5 books for 14 days each."),
            (r'(return|bring back)\s+(a\s+)?book',
             "To return a book: Go to 'My Books' in your dashboard and click 'Return'. "
             "You can also return it at the library desk."),
            (r'(fine|penalty|charge|fee)',
             "Fines are ₹5 per day for each overdue book. "
             "You can view and pay fines in your dashboard under 'My Fines'."),
            (r'(reserv|hold|queue)',
             "To reserve a book: Search for it and click 'Reserve' if it's currently unavailable. "
             "You'll be notified by email when it becomes available. Reservations are held for 3 days."),
            (r'(renew|extend|renewal)',
             "You can renew a book up to 2 times if no one else has reserved it. "
             "Go to 'My Books' and click 'Renew' on any active loan."),
            (r'(due date|deadline|when.*(return|bring))',
             "Check your due dates in 'My Books' on your dashboard. "
             "You'll also receive email reminders 3 days before the due date."),
            (r'(search|find|look|locate)\s+book',
             "Use the search bar at the top of the page to search by title, author, ISBN, or category. "
             "You can also filter by category, year, and availability."),
            (r'(how many|max|maximum)\s+books',
             "You can borrow a maximum of 5 books at one time. "
             "Each book can be borrowed for 14 days."),
            (r'(recommend|suggest|what.*read)',
             "Check the 'Recommendations' section in your dashboard for personalized book suggestions "
             "based on your reading history!"),
            (r'(password|forgot|reset|login)',
             "If you forgot your password, click 'Forgot Password' on the login page. "
             "An email with reset instructions will be sent to you."),
            (r'(contact|help|support|desk)',
             "You can reach our library desk at admin@library.com or visit us in person. "
             "Our staff is available Monday-Saturday, 9 AM - 6 PM."),
            (r'(hour|open|timing|schedule)',
             "The library is open Monday-Friday: 9 AM - 8 PM, Saturday: 9 AM - 6 PM, Sunday: Closed. "
             "Online borrowing is available 24/7!"),
        ]

    def _rule_based_response(self, message):
        """Generate response using pattern matching"""
        msg_lower = message.lower()
        for pattern, response in self.rules:
            if re.search(pattern, msg_lower):
                return response
        return ("I'm not sure about that specific question. "
                "Try checking your dashboard, or contact our library desk at admin@library.com. "
                "I can help with: issuing books, returns, fines, reservations, renewals, and searching for books!")

    def _ai_response(self, message, history=None):
        """Generate response using Anthropic Claude API"""
        try:
            import anthropic
            client = anthropic.Anthropic(api_key=self.api_key)

            messages = []
            if history:
                for h in history[-6:]:  # Last 6 messages for context
                    messages.append({"role": h['role'], "content": h['message']})
            messages.append({"role": "user", "content": message})

            response = client.messages.create(
                model="claude-haiku-4-5-20251001",  # Fast model for chatbot
                max_tokens=300,
                system=SYSTEM_PROMPT,
                messages=messages
            )
            return response.content[0].text
        except Exception as e:
            print(f"AI API error: {e}, falling back to rules")
            return self._rule_based_response(message)

    def get_response(self, message, user=None, history=None, db_context=None):
        """
        Main response method.
        Enriches response with real-time DB context if provided.
        """
        # Inject user-specific context
        context_info = ""
        if user and db_context:
            try:
                active = len(user.active_transactions)
                fine = user.total_fine
                if active:
                    context_info = f"[User context: {user.name} has {active} active book(s), fine: ₹{fine}] "
            except Exception:
                pass

        full_message = context_info + message

        if self.use_ai:
            return self._ai_response(full_message, history)
        else:
            return self._rule_based_response(message)

    def get_book_recommendations_response(self, books):
        """Format book recommendations as chatbot message"""
        if not books:
            return "I couldn't find personalized recommendations yet. Browse our catalog to get started!"
        titles = ', '.join([f'"{b["title"]}"' for b in books[:3]])
        return (f"Based on your reading history, you might enjoy: {titles}. "
                "Check the Recommendations section in your dashboard for more!")


chatbot = LibraryChatbot()
