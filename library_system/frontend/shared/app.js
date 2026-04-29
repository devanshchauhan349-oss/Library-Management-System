/* ============================================================
   CloudLib – Shared JavaScript Utilities
   ============================================================ */

// ── API Base ──────────────────────────────────────────────────
const API_BASE = 'http://localhost:5000/api';

// ── Auth helpers ──────────────────────────────────────────────
const Auth = {
  getToken:  () => localStorage.getItem('cl_token'),
  getUser:   () => { try { return JSON.parse(localStorage.getItem('cl_user')); } catch { return null; } },
  setSession:(token, user) => { localStorage.setItem('cl_token', token); localStorage.setItem('cl_user', JSON.stringify(user)); },
  clear:     () => { localStorage.removeItem('cl_token'); localStorage.removeItem('cl_user'); },
  isLoggedIn:() => !!localStorage.getItem('cl_token'),
  isAdmin:   () => { const u = Auth.getUser(); return u && u.role === 'admin'; },

  requireLogin(adminOnly = false) {
    if (!Auth.isLoggedIn()) { window.location.href = '/frontend/user/login.html'; return false; }
    if (adminOnly && !Auth.isAdmin()) { window.location.href = '/frontend/user/dashboard.html'; return false; }
    return true;
  },

  redirectIfLoggedIn() {
    if (Auth.isLoggedIn()) {
      window.location.href = Auth.isAdmin()
        ? '/frontend/admin/dashboard.html'
        : '/frontend/user/dashboard.html';
    }
  }
};

// ── HTTP client ───────────────────────────────────────────────
const Http = {
  async request(method, path, body = null) {
    const headers = { 'Content-Type': 'application/json' };
    const token = Auth.getToken();
    if (token) headers['Authorization'] = `Bearer ${token}`;

    const opts = { method, headers };
    if (body) opts.body = JSON.stringify(body);

    try {
      const res = await fetch(`${API_BASE}${path}`, opts);
      const data = await res.json();
      if (res.status === 401 || res.status === 422) { Auth.clear(); window.location.href = '/frontend/user/login.html'; }
      return { ok: res.ok, status: res.status, data };
    } catch (e) {
      return { ok: false, status: 0, data: { error: 'Network error. Is the server running?' } };
    }
  },
  get:    (path)        => Http.request('GET',    path),
  post:   (path, body)  => Http.request('POST',   path, body),
  put:    (path, body)  => Http.request('PUT',    path, body),
  delete: (path)        => Http.request('DELETE', path),
};

// ── Toast notifications ───────────────────────────────────────
const Toast = {
  container: null,
  init() {
    if (!document.getElementById('toast-container')) {
      this.container = document.createElement('div');
      this.container.id = 'toast-container';
      document.body.appendChild(this.container);
    } else {
      this.container = document.getElementById('toast-container');
    }
  },
  show(msg, type = 'info', duration = 3500) {
    if (!this.container) this.init();
    const icons = { success: '✅', error: '❌', info: 'ℹ️', warning: '⚠️' };
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.innerHTML = `<span>${icons[type] || 'ℹ️'}</span><span>${msg}</span>`;
    this.container.appendChild(toast);
    setTimeout(() => {
      toast.style.animation = 'fadeOut 0.3s ease forwards';
      setTimeout(() => toast.remove(), 300);
    }, duration);
  },
  success: (msg) => Toast.show(msg, 'success'),
  error:   (msg) => Toast.show(msg, 'error'),
  info:    (msg) => Toast.show(msg, 'info'),
  warning: (msg) => Toast.show(msg, 'warning'),
};
Toast.init();

// ── Modal helpers ─────────────────────────────────────────────
const Modal = {
  show(html, onClose) {
    const overlay = document.createElement('div');
    overlay.className = 'modal-overlay';
    overlay.innerHTML = `<div class="modal">${html}</div>`;
    document.body.appendChild(overlay);
    overlay.addEventListener('click', e => { if (e.target === overlay) this.close(overlay, onClose); });
    overlay.querySelector('.modal-close')?.addEventListener('click', () => this.close(overlay, onClose));
    return overlay;
  },
  close(overlay, cb) {
    overlay.remove();
    if (cb) cb();
  },
  confirm(message) {
    return new Promise(resolve => {
      const overlay = Modal.show(`
        <div class="modal-header">
          <h3 class="modal-title">⚠️ Confirm</h3>
          <button class="modal-close">✕</button>
        </div>
        <p style="margin-bottom:24px;color:var(--text2)">${message}</p>
        <div style="display:flex;gap:10px;justify-content:flex-end">
          <button class="btn-outline" id="modal-cancel">Cancel</button>
          <button class="btn-danger"  id="modal-confirm">Confirm</button>
        </div>
      `);
      overlay.querySelector('#modal-confirm').onclick = () => { overlay.remove(); resolve(true); };
      overlay.querySelector('#modal-cancel').onclick  = () => { overlay.remove(); resolve(false); };
      overlay.querySelector('.modal-close').onclick   = () => { overlay.remove(); resolve(false); };
    });
  }
};

// ── Sidebar builder ───────────────────────────────────────────
function buildSidebar(activeItem, role = 'user') {
  const user = Auth.getUser() || {};
  const userNav = [
    { id: 'dashboard',     icon: '🏠', label: 'Dashboard',      href: 'dashboard.html' },
    { id: 'books',         icon: '📚', label: 'Browse Books',    href: 'books.html' },
    { id: 'my-books',      icon: '📖', label: 'My Books',        href: 'my-books.html' },
    { id: 'reservations',  icon: '🔖', label: 'Reservations',    href: 'reservations.html' },
    { id: 'notifications', icon: '🔔', label: 'Notifications',   href: 'notifications.html' },
    { id: 'profile',       icon: '👤', label: 'Profile',         href: 'profile.html' },
  ];
  const adminNav = [
    { id: 'dashboard',    icon: '📊', label: 'Dashboard',       href: 'dashboard.html' },
    { id: 'books',        icon: '📚', label: 'Manage Books',    href: 'books.html' },
    { id: 'users',        icon: '👥', label: 'Manage Users',    href: 'users.html' },
    { id: 'transactions', icon: '🔄', label: 'Transactions',    href: 'transactions.html' },
    { id: 'overdue',      icon: '⚠️', label: 'Overdue',         href: 'overdue.html' },
    { id: 'reservations', icon: '🔖', label: 'Reservations',    href: 'reservations.html' },
    { id: 'reports',      icon: '📈', label: 'Reports',         href: 'reports.html' },
    { id: 'settings',     icon: '⚙️', label: 'Settings',        href: 'settings.html' },
  ];

  const nav = role === 'admin' ? adminNav : userNav;
  const initials = (user.name || 'U').charAt(0).toUpperCase();

  return `
    <div class="sidebar">
      <div class="sidebar-logo">
        <span class="logo-icon">📚</span>
        <div>
          <div class="logo-text">CloudLib</div>
          <div class="sidebar-role">${role.toUpperCase()} PORTAL</div>
        </div>
      </div>
      <nav class="sidebar-nav">
        ${nav.map(item => `
          <a href="${item.href}" class="nav-item ${activeItem === item.id ? 'active' : ''}">
            <span class="nav-icon">${item.icon}</span>
            <span>${item.label}</span>
          </a>
        `).join('')}
      </nav>
      <div class="sidebar-footer">
        <div class="sidebar-user">
          <div class="sidebar-avatar">${initials}</div>
          <div class="sidebar-user-info">
            <div class="user-name">${user.name || 'User'}</div>
            <div class="user-email">${user.email || ''}</div>
          </div>
        </div>
        <button class="btn-outline btn-sm" id="logout-btn" style="width:100%">🚪 Logout</button>
      </div>
    </div>
    <button class="hamburger" id="hamburger-btn">
      <span></span><span></span><span></span>
    </button>
  `;
}

function initSidebar() {
  document.getElementById('logout-btn')?.addEventListener('click', () => {
    Auth.clear();
    window.location.href = '/frontend/index.html';
  });
  document.getElementById('hamburger-btn')?.addEventListener('click', () => {
    document.querySelector('.sidebar')?.classList.toggle('open');
  });
}

// ── Chatbot Widget ────────────────────────────────────────────
function initChatbot() {
  const btn   = document.getElementById('chatbot-btn');
  const panel = document.getElementById('chatbot-panel');
  const input = document.getElementById('chatbot-input');
  const msgs  = document.getElementById('chatbot-messages');
  if (!btn || !panel) return;

  const sessionId = 'sess_' + Math.random().toString(36).substr(2, 9);

  function addMsg(text, type) {
    const div = document.createElement('div');
    div.className = `chat-msg ${type}`;
    // Render simple markdown-like bold and newlines
    const rendered = text
      .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
      .replace(/\n/g, '<br>');
    div.innerHTML = `<div class="chat-bubble">${rendered}</div>`;
    msgs.appendChild(div);
    msgs.scrollTop = msgs.scrollHeight;
  }

  function addWelcome() {
    addMsg("👋 Hi! I'm the CloudLib assistant.\n\nAsk me about book availability, due dates, fines, reservations, or library rules!", 'bot');
  }

  btn.addEventListener('click', () => {
    panel.classList.toggle('open');
    if (panel.classList.contains('open') && msgs.children.length === 0) addWelcome();
  });

  async function sendMsg() {
    const text = input.value.trim();
    if (!text) return;
    addMsg(text, 'user');
    input.value = '';

    // Typing indicator
    const typing = document.createElement('div');
    typing.className = 'chat-msg bot';
    typing.innerHTML = '<div class="chat-bubble" style="color:var(--text3)">Typing…</div>';
    msgs.appendChild(typing);
    msgs.scrollTop = msgs.scrollHeight;

    const { ok, data } = await Http.post('/chatbot/message', { message: text, session_id: sessionId });
    typing.remove();
    addMsg(ok ? data.reply : 'Sorry, I encountered an error. Please try again.', 'bot');
  }

  document.getElementById('chatbot-send')?.addEventListener('click', sendMsg);
  input?.addEventListener('keydown', e => { if (e.key === 'Enter') sendMsg(); });
}

// ── Utility functions ─────────────────────────────────────────
const Utils = {
  formatDate(dateStr) {
    if (!dateStr) return '—';
    return new Date(dateStr).toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' });
  },
  daysUntil(dateStr) {
    if (!dateStr) return null;
    const diff = Math.ceil((new Date(dateStr) - new Date()) / (1000 * 60 * 60 * 24));
    return diff;
  },
  dueBadge(dateStr, status) {
    if (status === 'returned') return '<span class="badge badge-green">Returned</span>';
    const days = Utils.daysUntil(dateStr);
    if (days === null) return '';
    if (days < 0)   return `<span class="badge badge-red">Overdue ${Math.abs(days)}d</span>`;
    if (days === 0) return `<span class="badge badge-red">Due Today</span>`;
    if (days <= 2)  return `<span class="badge badge-yellow">Due in ${days}d</span>`;
    return `<span class="badge badge-green">Due ${Utils.formatDate(dateStr)}</span>`;
  },
  statusBadge(status) {
    const map = {
      issued:   'badge-blue',
      returned: 'badge-green',
      overdue:  'badge-red',
      renewed:  'badge-yellow',
      pending:  'badge-yellow',
      ready:    'badge-green',
      cancelled:'badge-grey',
      fulfilled:'badge-blue',
    };
    return `<span class="badge ${map[status] || 'badge-grey'}">${status}</span>`;
  },
  availBadge(book) {
    if (book.available_copies > 0)
      return `<span class="badge badge-green">✓ ${book.available_copies} available</span>`;
    return `<span class="badge badge-red">✗ Unavailable</span>`;
  },
  starRating(rating) {
    const full = Math.round(rating);
    return '★'.repeat(full) + '☆'.repeat(5 - full);
  },
  debounce(fn, delay) {
    let t; return (...args) => { clearTimeout(t); t = setTimeout(() => fn(...args), delay); };
  },
  buildPagination(container, current, total, onPageClick) {
    if (total <= 1) { container.innerHTML = ''; return; }
    const pages = [];
    pages.push(`<button class="page-btn" ${current===1?'disabled':''} data-p="${current-1}">‹</button>`);
    for (let i = 1; i <= total; i++) {
      if (i === 1 || i === total || (i >= current-1 && i <= current+1)) {
        pages.push(`<button class="page-btn ${i===current?'active':''}" data-p="${i}">${i}</button>`);
      } else if (i === current-2 || i === current+2) {
        pages.push(`<span style="color:var(--text3);padding:0 4px">…</span>`);
      }
    }
    pages.push(`<button class="page-btn" ${current===total?'disabled':''} data-p="${current+1}">›</button>`);
    container.innerHTML = pages.join('');
    container.querySelectorAll('.page-btn:not([disabled])').forEach(btn => {
      btn.addEventListener('click', () => onPageClick(+btn.dataset.p));
    });
  }
};

// Auto-init chatbot if elements exist on page load
document.addEventListener('DOMContentLoaded', initChatbot);
