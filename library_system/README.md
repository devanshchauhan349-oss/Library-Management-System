# 📚 CloudLib – Cloud Library Management System

A fully-featured, cloud-ready Library Management System built with **Python/Flask**, **MySQL**, and **Vanilla JS**. Includes AI-powered book recommendations, a chatbot, automated email notifications, role-based dashboards, and Docker deployment.

---

## 🚀 Features

| Feature | Description |
|---|---|
| 🔐 Auth | JWT-based login, register, role-based access (Admin / User) |
| 📚 Books | Full CRUD, search, filter by category, availability tracking |
| 🔄 Transactions | Issue, return, renew books with automatic fine calculation |
| 🔖 Reservations | Queue-based reservation system with automatic notifications |
| 💰 Fines | Auto fine accrual (₹2/day), fine clearing by admin |
| 🤖 AI Recommendations | Collaborative + content-based filtering via scikit-learn |
| 💬 Chatbot | Rule-based NLP chatbot for book queries, due dates, fines |
| 📧 Email | Issue confirmations, due reminders, overdue alerts, reservation ready |
| ⏰ Scheduler | Automated daily overdue checks, reminders, reservation expiry |
| 📊 Admin Dashboard | Stats, charts, user management, overdue monitoring |
| ☁️ Cloud Ready | Dockerised with nginx + MySQL + Redis |

---

## 🗂️ Project Structure

```
library_system/
├── run.py                      # Dev server entry point
├── wsgi.py                     # Production WSGI entry point
├── config.py                   # App configuration classes
├── requirements.txt            # Python dependencies
├── .env.example                # Environment variable template
├── Dockerfile                  # Docker container config
├── docker-compose.yml          # Full stack orchestration
├── nginx.conf                  # Nginx reverse proxy config
│
├── backend/
│   ├── app.py                  # Flask app factory + extensions
│   ├── models/
│   │   ├── user.py             # User SQLAlchemy model
│   │   └── book.py             # Book, Transaction, Reservation, etc.
│   ├── routes/
│   │   ├── auth.py             # /api/auth – login, register, profile
│   │   ├── books.py            # /api/books – CRUD, search, reviews
│   │   ├── transactions.py     # /api/transactions – issue, return, renew
│   │   ├── reservations.py     # /api/reservations
│   │   ├── admin.py            # /api/admin – stats, users, overdue
│   │   ├── chatbot.py          # /api/chatbot – NLP message handler
│   │   ├── recommendations.py  # /api/recommendations – AI engine
│   │   └── notifications.py    # /api/notifications
│   └── utils/
│       ├── email_service.py    # Flask-Mail email helpers
│       └── scheduler_tasks.py  # APScheduler background jobs
│
├── frontend/
│   ├── index.html              # Landing page
│   ├── shared/
│   │   ├── style.css           # Global design system CSS
│   │   └── app.js              # Shared JS: Auth, Http, Toast, Modal, Utils
│   ├── user/
│   │   ├── login.html
│   │   ├── register.html
│   │   ├── dashboard.html
│   │   ├── books.html
│   │   ├── my-books.html
│   │   ├── reservations.html
│   │   ├── notifications.html
│   │   └── profile.html
│   └── admin/
│       ├── login.html
│       ├── dashboard.html
│       ├── books.html
│       ├── users.html
│       ├── transactions.html
│       ├── overdue.html
│       ├── reservations.html
│       ├── reports.html
│       └── settings.html
│
└── database/
    ├── schema.sql              # Full database schema + indexes
    └── seed_data.sql           # 15 sample books
```

---

## ⚡ Quick Start (Local)

### Prerequisites
- Python 3.10+
- MySQL 8.0+
- pip

### 1. Clone & install dependencies

```bash
cd library_system
pip install -r requirements.txt
```

### 2. Set up environment

```bash
cp .env.example .env
# Edit .env with your MySQL credentials and email settings
```

### 3. Set up database

```bash
mysql -u root -p < database/schema.sql
mysql -u root -p library_db < database/seed_data.sql
```

### 4. Run the server

```bash
python run.py
```

### 5. Open in browser

| URL | Description |
|---|---|
| `http://localhost:5000/frontend/index.html` | Landing page |
| `http://localhost:5000/frontend/user/login.html` | User login |
| `http://localhost:5000/frontend/admin/login.html` | Admin login |

**Default Admin credentials:**
- Email: `admin@library.com`
- Password: `Admin@1234`

> ⚠️ Change the admin password immediately after first login!

---

## 🐳 Docker Deployment

```bash
# Copy and fill environment variables
cp .env.example .env

# Build and start all services (Flask + MySQL + Redis)
docker-compose up --build -d

# View logs
docker-compose logs -f web

# Stop services
docker-compose down
```

Services started:
- `web`   → Flask app on port **5000**
- `db`    → MySQL on port **3306**
- `redis` → Redis on port **6379**

For production with nginx:
```bash
docker-compose --profile production up -d
```

---

## 📧 Email Setup (Gmail)

1. Enable **2-Factor Authentication** on your Gmail account
2. Go to Google Account → Security → **App Passwords**
3. Generate an App Password
4. Set in `.env`:

```env
MAIL_USERNAME=your-gmail@gmail.com
MAIL_PASSWORD=your-16-char-app-password
```

---

## 🤖 AI Recommendations

The system uses two recommendation strategies:

1. **Collaborative Filtering** – Finds users with similar borrowing history and recommends what they borrowed (requires scikit-learn + pandas)
2. **Content-Based Filtering** – Recommends books from your favourite categories

Cold-start users (no history) receive top-rated and trending books.

---

## 💬 Chatbot Capabilities

The built-in NLP chatbot handles:
- Book availability queries (`"Is 1984 available?"`)
- Personal due dates (`"When are my books due?"`)
- Fine balance (`"Do I have any fines?"`)
- Library rules, hours, how to borrow/return/reserve
- General help

---

## ⏰ Automated Tasks

| Task | Schedule | Description |
|---|---|---|
| Overdue check | Daily 1:00 AM | Marks overdue transactions, updates fines |
| Due reminders | Daily 8:00 AM | Sends email/in-app reminders 2 days before due |
| Reservation expiry | Daily 12:30 AM | Cancels expired reservations |

---

## 🔌 API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/auth/register` | Register new user |
| POST | `/api/auth/login` | Login → returns JWT |
| GET | `/api/auth/me` | Get current user |
| PUT | `/api/auth/profile` | Update profile/password |
| GET | `/api/books` | List/search books |
| POST | `/api/books` | Add book (admin) |
| PUT | `/api/books/:id` | Update book (admin) |
| DELETE | `/api/books/:id` | Delete book (admin) |
| POST | `/api/transactions/issue` | Issue book (admin) |
| PUT | `/api/transactions/return/:id` | Return book (admin) |
| PUT | `/api/transactions/renew/:id` | Renew book |
| GET | `/api/transactions` | List transactions |
| POST | `/api/reservations` | Place reservation |
| GET | `/api/reservations` | List reservations |
| GET | `/api/recommendations` | AI recommendations |
| GET | `/api/recommendations/trending` | Trending books |
| POST | `/api/chatbot/message` | Chat with bot |
| GET | `/api/admin/stats` | Dashboard stats |
| GET | `/api/admin/users` | All users (admin) |
| GET | `/api/admin/overdue` | Overdue list (admin) |
| POST | `/api/admin/notify` | Broadcast notification |
| GET | `/api/notifications` | User notifications |
| PUT | `/api/notifications/mark-read` | Mark all read |

---

## 🔒 Security Notes

- Change `SECRET_KEY` and `JWT_SECRET_KEY` in production
- Use HTTPS in production (configure nginx with SSL)
- Use strong MySQL passwords
- Admin password should be changed immediately after first login
- Rate limiting is enabled: 200 req/day, 60/hour per IP

---

## 📄 License

MIT License – free to use and modify for personal or commercial projects.
