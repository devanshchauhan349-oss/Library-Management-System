/**
 * app.js — CloudLib Frontend Application
 * Single-page application with vanilla JS, no frameworks needed.
 */

'use strict';

// ─── Global State ─────────────────────────────────────────────────────────────
const State = {
  user: null,
  currentPage: 'dashboard',
  searchTimer: null,
  chatSession: `sess_${Date.now()}`,
  notifPanelOpen: false,
};

// ─── API Helper ───────────────────────────────────────────────────────────────
async function api(path, method = 'GET', body = null) {
  const opts = {
    method,
    headers: { 'Content-Type': 'application/json' },
    credentials: 'include',
  };
  if (body) opts.body = JSON.stringify(body);
  const res = await fetch('/api' + path, opts);
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || 'Request failed');
  return data;
}

// ─── Toast Notifications ──────────────────────────────────────────────────────
function toast(msg, type = 'info') {
  const t = document.createElement('div');
  t.className = `toast ${type}`;
  t.textContent = msg;
  document.getElementById('toast-container').appendChild(t);
  setTimeout(() => t.remove(), 3000);
}

// ─── Modal ────────────────────────────────────────────────────────────────────
function openModal(html) {
  document.getElementById('modal-content').innerHTML = html;
  document.getElementById('modal-overlay').classList.remove('hidden');
}
function closeModal() {
  document.getElementById('modal-overlay').classList.add('hidden');
}

// ─── Auth ─────────────────────────────────────────────────────────────────────
function switchAuth(type) {
  document.getElementById('login-form').classList.toggle('hidden', type !== 'login');
  document.getElementById('register-form').classList.toggle('hidden', type !== 'register');
}

async function doLogin() {
  const email = document.getElementById('login-email').value;
  const password = document.getElementById('login-password').value;
  const errEl = document.getElementById('login-error');
  try {
    const data = await api('/auth/login', 'POST', { email, password });
    State.user = data.user;
    initApp();
  } catch (e) {
    errEl.textContent = e.message;
    errEl.classList.remove('hidden');
  }
}

async function doRegister() {
  const name = document.getElementById('reg-name').value;
  const email = document.getElementById('reg-email').value;
  const password = document.getElementById('reg-password').value;
  const phone = document.getElementById('reg-phone').value;
  const errEl = document.getElementById('reg-error');
  try {
    const data = await api('/auth/register', 'POST', { name, email, password, phone });
    State.user = data.user;
    initApp();
    toast('Welcome to CloudLib! 🎉', 'success');
  } catch (e) {
    errEl.textContent = e.message;
    errEl.classList.remove('hidden');
  }
}

async function doLogout() {
  await api('/auth/logout', 'POST');
  State.user = null;
  document.getElementById('app').classList.add('hidden');
  document.getElementById('auth-screen').classList.remove('hidden');
}

// ─── App Bootstrap ────────────────────────────────────────────────────────────
async function init() {
  setTimeout(() => document.getElementById('loader').classList.add('hidden'), 1200);
  try {
    const data = await api('/auth/me');
    State.user = data.user;
    initApp();
  } catch {
    document.getElementById('auth-screen').classList.remove('hidden');
  }
}

function initApp() {
  document.getElementById('auth-screen').classList.add('hidden');
  document.getElementById('app').classList.remove('hidden');
  renderSidebar();
  renderTopbarAvatar();
  loadNotifications();
  navigateTo('dashboard');
}

// ─── Sidebar ──────────────────────────────────────────────────────────────────
function renderSidebar() {
  const u = State.user;
  const isAdmin = u.role === 'admin';

  const userNav = `
    <div class="nav-section-title">Main</div>
    <div class="nav-item" onclick="navigateTo('dashboard')"><span class="nav-icon">🏠</span> Dashboard</div>
    <div class="nav-item" onclick="navigateTo('books')"><span class="nav-icon">📚</span> Browse Books</div>
    <div class="nav-item" onclick="navigateTo('my-books')"><span class="nav-icon">📖</span> My Books</div>
    <div class="nav-item" onclick="navigateTo('reservations')"><span class="nav-icon">🔖</span> My Reservations</div>
    <div class="nav-section-title">Discover</div>
    <div class="nav-item" onclick="navigateTo('recommendations')"><span class="nav-icon">✨</span> Recommendations</div>
    <div class="nav-item" onclick="navigateTo('profile')"><span class="nav-icon">👤</span> My Profile</div>
  `;

  const adminNav = `
    <div class="nav-section-title">Admin</div>
    <div class="nav-item" onclick="navigateTo('dashboard')"><span class="nav-icon">📊</span> Dashboard</div>
    <div class="nav-item" onclick="navigateTo('manage-books')"><span class="nav-icon">📚</span> Manage Books</div>
    <div class="nav-item" onclick="navigateTo('manage-users')"><span class="nav-icon">👥</span> Manage Users</div>
    <div class="nav-item" onclick="navigateTo('all-transactions')"><span class="nav-icon">🔄</span> Transactions</div>
    <div class="nav-item" onclick="navigateTo('reservations-admin')"><span class="nav-icon">🔖</span> Reservations</div>
    <div class="nav-section-title">System</div>
    <div class="nav-item" onclick="navigateTo('reports')"><span class="nav-icon">📈</span> Reports</div>
    <div class="nav-item" onclick="navigateTo('profile')"><span class="nav-icon">👤</span> Profile</div>
  `;

  document.getElementById('sidebar-nav').innerHTML = isAdmin ? adminNav : userNav;
  document.getElementById('sidebar-user').innerHTML = `
    <div class="sidebar-user-info">
      <div class="sidebar-user-avatar"><img src="/static/images/default.png" alt="User" /></div>
      <div>
        <div class="sidebar-user-name">${u.name}</div>
        <div class="sidebar-user-role">${u.role}</div>
      </div>
    </div>
    <button class="btn-logout" onclick="doLogout()">🚪 Sign Out</button>
  `;
}

function renderTopbarAvatar() {
  // Avatar updated if needed
}

function toggleSidebar() {
  document.getElementById('sidebar').classList.toggle('open');
}

// ─── Navigation ───────────────────────────────────────────────────────────────
async function navigateTo(page, params = {}) {
  State.currentPage = page;

  document.querySelectorAll('.nav-item').forEach(el => el.classList.remove('active'));
  document.querySelectorAll('.nav-item').forEach(el => {
    if (el.getAttribute('onclick') && el.getAttribute('onclick').includes(`'${page}'`)) {
      el.classList.add('active');
    }
  });

  const content = document.getElementById('content');
  content.innerHTML = '<div class="page"><p style="padding:40px;color:#94a3b8;">Loading…</p></div>';

  const pages = {
    dashboard: renderDashboard,
    books: renderBooks,
    'my-books': renderMyBooks,
    reservations: renderReservations,
    recommendations: renderRecommendations,
    profile: renderProfile,
    'manage-books': renderManageBooks,
    'manage-users': renderManageUsers,
    'all-transactions': renderAllTransactions,
    'reservations-admin': renderReservationsAdmin,
    reports: renderReports,
  };

  if (pages[page]) {
    await pages[page](params);
  } else {
    content.innerHTML = `<div class="page"><div class="empty-state"><div class="empty-state-icon">🚧</div><div class="empty-state-title">Page not found</div></div></div>`;
  }
}

// ─── DASHBOARD ────────────────────────────────────────────────────────────────
async function renderDashboard() {
  const content = document.getElementById('content');
  const isAdmin = State.user.role === 'admin';

  if (isAdmin) {
    try {
      const data = await api('/admin/dashboard');
      const s = data.stats;
      content.innerHTML = `
        <div class="page">
          <div class="page-header">
            <div>
              <div class="page-title">Admin Dashboard</div>
              <div class="page-subtitle">Welcome back, ${State.user.name}</div>
            </div>
            <button class="btn-gold" onclick="api('/admin/update-overdue','POST').then(()=>toast('Overdue updated','success'))">
              🔄 Update Overdue
            </button>
          </div>
          <div class="stats-grid">
            <div class="stat-card"><div class="stat-icon blue">📚</div><div><div class="stat-value">${s.total_books}</div><div class="stat-label">Total Books</div></div></div>
            <div class="stat-card"><div class="stat-icon green">👥</div><div><div class="stat-value">${s.total_users}</div><div class="stat-label">Members</div></div></div>
            <div class="stat-card"><div class="stat-icon orange">📖</div><div><div class="stat-value">${s.active_issues}</div><div class="stat-label">Active Issues</div></div></div>
            <div class="stat-card"><div class="stat-icon red">⚠️</div><div><div class="stat-value">${s.overdue_count}</div><div class="stat-label">Overdue</div></div></div>
            <div class="stat-card"><div class="stat-icon gold">₹</div><div><div class="stat-value">${s.total_fines.toFixed(0)}</div><div class="stat-label">Pending Fines (₹)</div></div></div>
            <div class="stat-card"><div class="stat-icon green">📅</div><div><div class="stat-value">${s.monthly_issues}</div><div class="stat-label">This Month</div></div></div>
          </div>
          <div class="grid-2">
            <div class="card">
              <div class="card-title">Recent Transactions</div>
              <div class="table-wrap"><table>
                <thead><tr><th>User</th><th>Book</th><th>Due</th><th>Status</th></tr></thead>
                <tbody>
                  ${data.recent_transactions.map(t => `
                    <tr>
                      <td>${t.user_name}</td>
                      <td>${t.book_title}</td>
                      <td>${t.due_date}</td>
                      <td><span class="status-badge status-${t.status}">${t.status}</span></td>
                    </tr>`).join('')}
                </tbody>
              </table></div>
            </div>
            <div class="card">
              <div class="card-title">⚠️ Overdue Books</div>
              <div class="table-wrap"><table>
                <thead><tr><th>User</th><th>Book</th><th>Days Late</th><th>Fine</th></tr></thead>
                <tbody>
                  ${data.overdue_transactions.map(t => {
                    const late = Math.max(0, Math.floor((Date.now() - new Date(t.due_date)) / 86400000));
                    return `<tr>
                      <td>${t.user_name}</td>
                      <td>${t.book_title}</td>
                      <td style="color:var(--red)">${late}d</td>
                      <td style="color:var(--red)">₹${t.fine_amount}</td>
                    </tr>`;
                  }).join('')}
                </tbody>
              </table></div>
            </div>
          </div>
          <div class="card">
            <div class="card-title">🔥 Most Popular Books</div>
            <div class="books-grid">
              ${data.popular_books.map(b => bookCardHTML(b)).join('')}
            </div>
          </div>
        </div>`;
    } catch (e) {
      content.innerHTML = `<div class="page"><div class="card">${e.message}</div></div>`;
    }
  } else {
    try {
      const [txns, notifs] = await Promise.all([
        api('/transactions/my'),
        api('/notifications/'),
      ]);
      const active = txns.transactions.filter(t => ['issued','overdue'].includes(t.status));
      const fine = State.user.total_fine || 0;

      content.innerHTML = `
        <div class="page">
          <div class="page-header">
            <div>
              <div class="page-title">Hello, ${State.user.name.split(' ')[0]} 👋</div>
              <div class="page-subtitle">Here's your library overview</div>
            </div>
          </div>
          ${fine > 0 ? `<div class="fine-alert"><div class="fine-alert-icon">⚠️</div><div><strong>Outstanding Fine: ₹${fine.toFixed(2)}</strong><br>Please clear your fine to issue new books.</div></div>` : ''}
          <div class="stats-grid">
            <div class="stat-card"><div class="stat-icon blue">📖</div><div><div class="stat-value">${active.length}</div><div class="stat-label">Books Issued</div></div></div>
            <div class="stat-card"><div class="stat-icon orange">⚠️</div><div><div class="stat-value">${active.filter(t=>t.status==='overdue').length}</div><div class="stat-label">Overdue</div></div></div>
            <div class="stat-card"><div class="stat-icon red">₹</div><div><div class="stat-value">${fine.toFixed(0)}</div><div class="stat-label">Fine (₹)</div></div></div>
            <div class="stat-card"><div class="stat-icon green">✅</div><div><div class="stat-value">${txns.transactions.filter(t=>t.status==='returned').length}</div><div class="stat-label">Returned</div></div></div>
          </div>
          <div class="card">
            <div class="card-title">📚 Currently Issued Books</div>
            ${active.length === 0 ? '<div class="empty-state"><div class="empty-state-icon">📭</div><p>No books currently issued. <a href="#" onclick="navigateTo(\'books\')">Browse books</a></p></div>' :
              `<div class="table-wrap"><table>
                <thead><tr><th>Book</th><th>Issued</th><th>Due Date</th><th>Days Left</th><th>Status</th><th>Actions</th></tr></thead>
                <tbody>
                  ${active.map(t => `
                    <tr>
                      <td><strong>${t.book_title}</strong><br><small style="color:var(--gray-400)">${t.book_author}</small></td>
                      <td>${t.issue_date}</td>
                      <td>${t.due_date}</td>
                      <td style="color:${t.days_remaining < 0 ? 'var(--red)' : t.days_remaining <= 3 ? 'var(--orange)' : 'var(--green)'}">
                        ${t.days_remaining < 0 ? `${Math.abs(t.days_remaining)}d overdue` : `${t.days_remaining}d left`}
                      </td>
                      <td><span class="status-badge status-${t.status}">${t.status}</span></td>
                      <td>
                        <button class="btn-outline btn-sm" onclick="returnBook(${t.id})">Return</button>
                        ${t.renewed_count < 2 ? `<button class="btn-gold btn-sm" style="margin-left:4px" onclick="renewBook(${t.id})">Renew</button>` : ''}
                      </td>
                    </tr>`).join('')}
                </tbody>
              </table></div>`}
          </div>
          <div class="card">
            <div class="card-title">🔔 Recent Notifications</div>
            ${notifs.notifications.slice(0,5).map(n => `
              <div class="notif-item ${n.is_read ? '' : 'unread'}">
                <div class="notif-item-title">${n.title}</div>
                <div class="notif-item-msg">${n.message}</div>
                <div class="notif-item-time">${new Date(n.created_at).toLocaleDateString()}</div>
              </div>`).join('') || '<p style="color:var(--gray-400);padding:16px;">No notifications</p>'}
          </div>
        </div>`;
    } catch (e) {
      content.innerHTML = `<p>${e.message}</p>`;
    }
  }
}

// ─── BOOKS PAGE ───────────────────────────────────────────────────────────────
let currentBookPage = 1;
let currentFilters = {};

async function renderBooks(params = {}) {
  const content = document.getElementById('content');
  try {
    const cats = await api('/books/categories');
    content.innerHTML = `
      <div class="page">
        <div class="page-header">
          <div><div class="page-title">Browse Books</div><div class="page-subtitle">Explore our complete collection</div></div>
        </div>
        <div class="filters-bar">
          <input type="search" id="book-search" placeholder="Search title, author, ISBN…" oninput="filterBooks()" style="flex:1;min-width:200px" />
          <select id="cat-filter" onchange="filterBooks()">
            <option value="">All Categories</option>
            ${cats.categories.map(c => `<option value="${c.id}">${c.name}</option>`).join('')}
          </select>
          <select id="sort-filter" onchange="filterBooks()">
            <option value="title">A–Z</option>
            <option value="popular">Most Popular</option>
            <option value="rating">Top Rated</option>
            <option value="newest">Newest</option>
          </select>
          <label style="display:flex;align-items:center;gap:6px;font-size:0.88rem;cursor:pointer">
            <input type="checkbox" id="avail-filter" onchange="filterBooks()" /> Available only
          </label>
        </div>
        <div id="books-results" class="books-grid"></div>
        <div id="books-pagination" class="pagination"></div>
      </div>`;
    filterBooks();
  } catch (e) {
    content.innerHTML = `<p>${e.message}</p>`;
  }
}

// FIX 1: correct param names — 'category' not 'category_id', 'available=1' not 'available=true'
// FIX 2: removed trailing slash from /books
async function filterBooks(page = 1) {
  const q          = document.getElementById('book-search')?.value || '';
  const category   = document.getElementById('cat-filter')?.value || '';
  const sort       = document.getElementById('sort-filter')?.value || 'title';
  const available  = document.getElementById('avail-filter')?.checked || false;

  let url = `/books?page=${page}&sort=${sort}`;
  if (q)         url += `&q=${encodeURIComponent(q)}`;
  if (category)  url += `&category=${category}`;        // ✅ matches backend param name
  if (available) url += `&available=1`;                 // ✅ matches backend check avail == '1'

  try {
    const data = await api(url);
    const grid = document.getElementById('books-results');
    if (!grid) return;
    grid.innerHTML = data.books.length
      ? data.books.map(b => bookCardHTML(b)).join('')
      : '<div class="empty-state" style="grid-column:1/-1"><div class="empty-state-icon">🔍</div><div class="empty-state-title">No books found</div></div>';

    const pag = document.getElementById('books-pagination');
    pag.innerHTML = '';
    for (let i = 1; i <= data.pages; i++) {
      const btn = document.createElement('button');
      btn.className = `page-btn ${i === page ? 'active' : ''}`;
      btn.textContent = i;
      btn.onclick = () => filterBooks(i);
      pag.appendChild(btn);
    }
  } catch (e) {
    toast(e.message, 'error');
  }
}

// FIX 3: cover_image can be a full URL (https://...) or a local filename — handle both
function bookCardHTML(b) {
  const stars = '⭐'.repeat(Math.round(b.average_rating || b.rating || 0));
  const coverSrc = b.cover_image
    ? (b.cover_image.startsWith('http')
        ? b.cover_image
        : `/static/images/${b.cover_image}`)
    : null;

  return `
    <div class="book-card" onclick="showBookDetail(${b.id})">
      <div class="book-cover">
        ${coverSrc
          ? `<img src="${coverSrc}" alt="${b.title}" onerror="this.style.display='none'" />`
          : '📖'}
        <span class="book-avail-badge ${b.available_copies > 0 ? 'available' : 'unavailable'}">
          ${b.available_copies > 0 ? `${b.available_copies} avail.` : 'Unavailable'}
        </span>
      </div>
      <div class="book-info">
        ${b.recommendation_reason ? `<div class="rec-reason">${b.recommendation_reason}</div>` : ''}
        <div class="book-title">${b.title}</div>
        <div class="book-author">${b.author}</div>
        <div class="book-meta">
          <div class="book-rating">${stars || '☆☆☆☆☆'} <small>${Number(b.average_rating || b.rating || 0).toFixed(1)}</small></div>
          <span class="book-category">${b.category}</span>
        </div>
      </div>
    </div>`;
}

async function showBookDetail(bookId) {
  try {
    const data = await api(`/books/${bookId}`);
    const b = data.book;
    const stars = Array.from({length: 5}, (_, i) =>
      `<span class="star ${i < Math.round(b.average_rating || b.rating) ? 'selected' : ''}" 
        style="color:${i < Math.round(b.average_rating || b.rating) ? 'var(--gold)' : 'var(--gray-200)'}">★</span>`
    ).join('');

    // FIX: same cover_image handling in detail modal
    const coverSrc = b.cover_image
      ? (b.cover_image.startsWith('http')
          ? b.cover_image
          : `/static/images/${b.cover_image}`)
      : null;

    openModal(`
      <div class="book-detail-layout">
        <div>
          <div class="book-detail-cover">
            ${coverSrc ? `<img src="${coverSrc}" onerror="this.style.display='none'" />` : '📖'}
          </div>
          <div style="text-align:center;margin-top:12px;">
            <span class="book-avail-badge ${b.available_copies > 0 ? 'available' : 'unavailable'}" style="position:static;display:inline-block">
              ${b.available_copies > 0 ? `${b.available_copies} of ${b.total_copies} available` : 'All copies issued'}
            </span>
          </div>
        </div>
        <div>
          <div class="book-detail-title">${b.title}</div>
          <div class="book-detail-author">by ${b.author}</div>
          <div style="margin-bottom:12px">${stars} <span style="font-size:0.85rem;color:var(--gray-600)">(${b.average_rating || b.rating || 0}/5)</span></div>
          
          <div class="book-meta-grid">
            <div class="book-meta-item"><div class="book-meta-key">Category</div><div class="book-meta-val">${b.category}</div></div>
            <div class="book-meta-item"><div class="book-meta-key">Publisher</div><div class="book-meta-val">${b.publisher || '—'}</div></div>
            <div class="book-meta-item"><div class="book-meta-key">Year</div><div class="book-meta-val">${b.publication_year || b.year_published || '—'}</div></div>
            <div class="book-meta-item"><div class="book-meta-key">Language</div><div class="book-meta-val">${b.language}</div></div>
            <div class="book-meta-item"><div class="book-meta-key">Pages</div><div class="book-meta-val">${b.pages || '—'}</div></div>
            <div class="book-meta-item"><div class="book-meta-key">ISBN</div><div class="book-meta-val">${b.isbn || '—'}</div></div>
            <div class="book-meta-item"><div class="book-meta-key">Shelf</div><div class="book-meta-val">${b.location_shelf || '—'}</div></div>
            <div class="book-meta-item"><div class="book-meta-key">Borrowed</div><div class="book-meta-val">${b.borrow_count} times</div></div>
          </div>

          ${b.description ? `<p style="color:var(--gray-600);font-size:0.9rem;line-height:1.6;margin-bottom:16px">${b.description}</p>` : ''}

          <div class="book-detail-actions">
            ${b.available_copies > 0
              ? `<button class="btn-primary" onclick="issueBook(${b.id});closeModal()">📖 Issue Book</button>`
              : `<button class="btn-gold" onclick="reserveBook(${b.id});closeModal()">🔖 Reserve</button>`}
            ${State.user.role === 'admin' ? `<button class="btn-outline" onclick="closeModal();showEditBook(${b.id})">✏️ Edit</button>` : ''}
          </div>

          ${b.reviews && b.reviews.length > 0 ? `
            <div style="margin-top:16px">
              <div class="card-title" style="font-size:1rem">Reviews</div>
              ${b.reviews.slice(0,3).map(r => `
                <div style="padding:10px 0;border-bottom:1px solid var(--gray-100)">
                  <strong>${r.user_name}</strong> — ${'⭐'.repeat(r.rating || 0)}
                  <p style="font-size:0.85rem;color:var(--gray-600);margin-top:4px">${r.review_text || ''}</p>
                </div>`).join('')}
            </div>` : ''}
        </div>
      </div>`);
  } catch (e) {
    toast(e.message, 'error');
  }
}

// ─── Issue / Return / Renew ───────────────────────────────────────────────────
async function issueBook(bookId) {
  try {
    await api('/transactions/issue', 'POST', { book_id: bookId });
    toast('Book issued successfully! Due in 14 days.', 'success');
    if (State.currentPage === 'books') filterBooks();
  } catch (e) {
    toast(e.message, 'error');
  }
}

async function reserveBook(bookId) {
  try {
    const data = await api(`/books/${bookId}/reserve`, 'POST');
    toast(data.message, 'success');
  } catch (e) {
    toast(e.message, 'error');
  }
}

async function returnBook(transactionId) {
  if (!confirm('Return this book?')) return;
  try {
    const data = await api('/transactions/return', 'POST', { transaction_id: transactionId });
    toast(`Book returned! ${data.fine_amount > 0 ? 'Fine: ₹' + data.fine_amount : 'No fine.'}`, 'success');
    navigateTo('dashboard');
  } catch (e) {
    toast(e.message, 'error');
  }
}

async function renewBook(transactionId) {
  try {
    await api('/transactions/renew', 'POST', { transaction_id: transactionId });
    toast('Book renewed for another 14 days!', 'success');
    navigateTo('dashboard');
  } catch (e) {
    toast(e.message, 'error');
  }
}

// ─── MY BOOKS ─────────────────────────────────────────────────────────────────
async function renderMyBooks() {
  const content = document.getElementById('content');
  try {
    const data = await api('/transactions/my');
    const active = data.transactions.filter(t => ['issued', 'overdue'].includes(t.status));
    const history = data.transactions.filter(t => t.status === 'returned');

    content.innerHTML = `
      <div class="page">
        <div class="page-header"><div class="page-title">My Books</div></div>
        <div class="card">
          <div class="card-title">Currently Issued (${active.length})</div>
          ${active.length === 0
            ? '<div class="empty-state"><div class="empty-state-icon">📭</div><div class="empty-state-title">No books currently issued</div></div>'
            : `<div class="table-wrap"><table>
              <thead><tr><th>Book</th><th>Issue Date</th><th>Due Date</th><th>Days</th><th>Status</th><th>Fine</th><th>Actions</th></tr></thead>
              <tbody>
                ${active.map(t => `
                  <tr>
                    <td><strong>${t.book_title}</strong><br><small>${t.book_author}</small></td>
                    <td>${t.issue_date}</td>
                    <td>${t.due_date}</td>
                    <td style="color:${t.days_remaining < 0 ? 'var(--red)' : t.days_remaining <= 3 ? 'var(--orange)' : 'inherit'}">
                      ${t.days_remaining < 0 ? `${Math.abs(t.days_remaining)}d late` : `${t.days_remaining}d left`}
                    </td>
                    <td><span class="status-badge status-${t.status}">${t.status}</span></td>
                    <td>${t.fine_amount > 0 ? `<span style="color:var(--red)">₹${t.fine_amount}</span>` : '—'}</td>
                    <td style="display:flex;gap:6px">
                      <button class="btn-outline btn-sm" onclick="returnBook(${t.id})">Return</button>
                      ${t.renewed_count < 2 ? `<button class="btn-gold btn-sm" onclick="renewBook(${t.id})">Renew</button>` : '<span style="font-size:0.75rem;color:var(--gray-400)">Max renewals</span>'}
                    </td>
                  </tr>`).join('')}
              </tbody>
            </table></div>`}
        </div>
        <div class="card">
          <div class="card-title">Borrowing History (${history.length})</div>
          ${history.length === 0 ? '<p style="color:var(--gray-400)">No history yet</p>' :
            `<div class="table-wrap"><table>
              <thead><tr><th>Book</th><th>Issued</th><th>Returned</th><th>Fine</th><th>Paid</th></tr></thead>
              <tbody>
                ${history.map(t => `
                  <tr>
                    <td>${t.book_title}</td>
                    <td>${t.issue_date}</td>
                    <td>${t.return_date || '—'}</td>
                    <td>${t.fine_amount > 0 ? `₹${t.fine_amount}` : '—'}</td>
                    <td>${t.fine_paid ? '✅' : t.fine_amount > 0 ? '❌' : '—'}</td>
                  </tr>`).join('')}
              </tbody>
            </table></div>`}
        </div>
      </div>`;
  } catch (e) {
    content.innerHTML = `<p>${e.message}</p>`;
  }
}

// ─── RESERVATIONS ─────────────────────────────────────────────────────────────
async function renderReservations() {
  const content = document.getElementById('content');
  try {
    const data = await api('/books/reservations/my');
    content.innerHTML = `
      <div class="page">
        <div class="page-header"><div class="page-title">My Reservations</div></div>
        <div class="card">
          ${data.reservations.length === 0
            ? `<div class="empty-state"><div class="empty-state-icon">🔖</div><div class="empty-state-title">No reservations</div><p>Reserve books that are currently unavailable.</p></div>`
            : `<div class="table-wrap"><table>
              <thead><tr><th>Book</th><th>Reserved On</th><th>Status</th><th>Queue</th><th>Expiry</th><th>Action</th></tr></thead>
              <tbody>
                ${data.reservations.map(r => `
                  <tr>
                    <td><strong>${r.book_title}</strong></td>
                    <td>${new Date(r.reservation_date).toLocaleDateString()}</td>
                    <td><span class="status-badge status-${r.status}">${r.status}</span></td>
                    <td>#${r.queue_position}</td>
                    <td>${r.expiry_date || '—'}</td>
                    <td>
                      ${['pending','ready'].includes(r.status)
                        ? `<button class="btn-danger btn-sm" onclick="cancelReservation(${r.id})">Cancel</button>`
                        : '—'}
                    </td>
                  </tr>`).join('')}
              </tbody>
            </table></div>`}
        </div>
      </div>`;
  } catch (e) {
    content.innerHTML = `<p>${e.message}</p>`;
  }
}

async function cancelReservation(id) {
  if (!confirm('Cancel this reservation?')) return;
  try {
    await api(`/books/reservations/${id}/cancel`, 'POST');
    toast('Reservation cancelled', 'success');
    renderReservations();
  } catch (e) {
    toast(e.message, 'error');
  }
}

// ─── RECOMMENDATIONS ──────────────────────────────────────────────────────────
async function renderRecommendations() {
  const content = document.getElementById('content');
  content.innerHTML = `<div class="page"><div class="page-header"><div class="page-title">✨ For You</div></div><p style="color:var(--gray-400)">Loading recommendations…</p></div>`;
  try {
    const data = await api('/books/recommendations');
    content.innerHTML = `
      <div class="page">
        <div class="page-header"><div><div class="page-title">✨ Recommended For You</div><div class="page-subtitle">Personalized picks based on your reading history</div></div></div>
        <div class="card">
          <div class="card-title">🎯 Handpicked For You</div>
          <div class="books-grid">
            ${data.recommendations.length
              ? data.recommendations.map(b => bookCardHTML(b)).join('')
              : '<div class="empty-state" style="grid-column:1/-1"><div class="empty-state-icon">📚</div><div class="empty-state-title">Borrow some books to get recommendations!</div></div>'}
          </div>
        </div>
        <div class="card">
          <div class="card-title">🔥 Trending This Month</div>
          <div class="books-grid">
            ${data.trending.map(b => bookCardHTML(b)).join('')}
          </div>
        </div>
      </div>`;
  } catch (e) {
    content.innerHTML = `<p>${e.message}</p>`;
  }
}

// ─── PROFILE ──────────────────────────────────────────────────────────────────
async function renderProfile() {
  const content = document.getElementById('content');
  const u = State.user;
  content.innerHTML = `
    <div class="page">
      <div class="page-title" style="margin-bottom:20px">My Profile</div>
      <div class="profile-header">
        <div class="profile-avatar">👤</div>
        <div>
          <div class="profile-name">${u.name}</div>
          <div class="profile-email">${u.email}</div>
          <span class="profile-role">${u.role}</span>
          <div style="margin-top:8px;color:var(--gray-600);font-size:0.88rem">Member since ${new Date(u.membership_date || Date.now()).toLocaleDateString()}</div>
        </div>
      </div>
      <div class="grid-2">
        <div class="card">
          <div class="card-title">Update Profile</div>
          <div class="form-group"><label>Full Name</label><input type="text" id="p-name" value="${u.name}" /></div>
          <div class="form-group"><label>Phone</label><input type="tel" id="p-phone" value="${u.phone || ''}" /></div>
          <div class="form-group"><label>Address</label><textarea id="p-address" rows="3">${u.address || ''}</textarea></div>
          <button class="btn-primary" onclick="updateProfile()">Save Changes</button>
        </div>
        <div class="card">
          <div class="card-title">Change Password</div>
          <div class="form-group"><label>Current Password</label><input type="password" id="p-cur-pw" /></div>
          <div class="form-group"><label>New Password</label><input type="password" id="p-new-pw" /></div>
          <button class="btn-primary" onclick="changePassword()">Update Password</button>
          <div style="margin-top:20px;padding-top:20px;border-top:1px solid var(--gray-200)">
            <div class="card-title">📊 Your Stats</div>
            <div class="stat-card" style="margin-bottom:10px"><div class="stat-icon blue">📖</div><div><div class="stat-value">${u.active_books}</div><div class="stat-label">Active Books</div></div></div>
            <div class="stat-card"><div class="stat-icon red">₹</div><div><div class="stat-value">${(u.total_fine||0).toFixed(0)}</div><div class="stat-label">Outstanding Fine</div></div></div>
          </div>
        </div>
      </div>
    </div>`;
}

async function updateProfile() {
  try {
    const data = await api(`/admin/users/${State.user.id}`, 'PUT', {
      name: document.getElementById('p-name').value,
      phone: document.getElementById('p-phone').value,
      address: document.getElementById('p-address').value,
    });
    State.user.name = data.user.name;
    toast('Profile updated!', 'success');
  } catch (e) { toast(e.message, 'error'); }
}

async function changePassword() {
  try {
    await api('/auth/change-password', 'POST', {
      current_password: document.getElementById('p-cur-pw').value,
      new_password: document.getElementById('p-new-pw').value,
    });
    toast('Password changed!', 'success');
  } catch (e) { toast(e.message, 'error'); }
}

// ─── ADMIN: MANAGE BOOKS ──────────────────────────────────────────────────────
async function renderManageBooks() {
  const content = document.getElementById('content');
  content.innerHTML = `
    <div class="page">
      <div class="page-header">
        <div><div class="page-title">Manage Books</div></div>
        <button class="btn-primary" onclick="showAddBookModal()">+ Add Book</button>
      </div>
      <div class="filters-bar">
        <input type="search" id="admin-book-search" placeholder="Search…" oninput="adminFilterBooks()" style="flex:1" />
      </div>
      <div class="card">
        <div id="admin-books-table"></div>
        <div id="admin-books-pag" class="pagination" style="margin-top:16px"></div>
      </div>
    </div>`;
  adminFilterBooks();
}

// FIX: removed trailing slash from /books
async function adminFilterBooks(page = 1) {
  const q = document.getElementById('admin-book-search')?.value || '';
  const data = await api(`/books?page=${page}&q=${encodeURIComponent(q)}`);
  document.getElementById('admin-books-table').innerHTML = `
    <div class="table-wrap"><table>
      <thead><tr><th>Title</th><th>Author</th><th>Category</th><th>Copies</th><th>Available</th><th>Borrowed</th><th>Actions</th></tr></thead>
      <tbody>
        ${data.books.map(b => `
          <tr>
            <td><strong>${b.title}</strong></td>
            <td>${b.author}</td>
            <td>${b.category}</td>
            <td>${b.total_copies}</td>
            <td>${b.available_copies}</td>
            <td>${b.borrow_count}</td>
            <td style="display:flex;gap:6px">
              <button class="btn-outline btn-sm" onclick="showEditBook(${b.id})">Edit</button>
              <button class="btn-danger btn-sm" onclick="deleteBook(${b.id})">Delete</button>
            </td>
          </tr>`).join('')}
      </tbody>
    </table></div>`;

  const pag = document.getElementById('admin-books-pag');
  pag.innerHTML = '';
  for (let i = 1; i <= data.pages; i++) {
    const btn = document.createElement('button');
    btn.className = `page-btn ${i === page ? 'active' : ''}`;
    btn.textContent = i;
    btn.onclick = () => adminFilterBooks(i);
    pag.appendChild(btn);
  }
}

function showAddBookModal() {
  openModal(`
    <div class="modal-title">Add New Book</div>
    <div class="form-row">
      <div class="form-group"><label>Title *</label><input id="nb-title" /></div>
      <div class="form-group"><label>Author *</label><input id="nb-author" /></div>
    </div>
    <div class="form-row">
      <div class="form-group"><label>ISBN</label><input id="nb-isbn" /></div>
      <div class="form-group"><label>Publisher</label><input id="nb-publisher" /></div>
    </div>
    <div class="form-row">
      <div class="form-group"><label>Year</label><input type="number" id="nb-year" /></div>
      <div class="form-group"><label>Copies</label><input type="number" id="nb-copies" value="1" min="1" /></div>
    </div>
    <div class="form-group"><label>Description</label><textarea id="nb-desc" rows="3"></textarea></div>
    <div class="form-row">
      <div class="form-group"><label>Shelf Location</label><input id="nb-shelf" /></div>
      <div class="form-group"><label>Tags (comma-separated)</label><input id="nb-tags" placeholder="fiction,classic,novel" /></div>
    </div>
    <button class="btn-primary btn-full" onclick="addBook()">Add Book</button>`);
}

async function addBook() {
  try {
    await api('/books', 'POST', {
      title: document.getElementById('nb-title').value,
      author: document.getElementById('nb-author').value,
      isbn: document.getElementById('nb-isbn').value,
      publisher: document.getElementById('nb-publisher').value,
      publication_year: document.getElementById('nb-year').value,
      total_copies: document.getElementById('nb-copies').value,
      description: document.getElementById('nb-desc').value,
      location_shelf: document.getElementById('nb-shelf').value,
      tags: document.getElementById('nb-tags').value,
    });
    closeModal();
    toast('Book added!', 'success');
    adminFilterBooks();
  } catch (e) { toast(e.message, 'error'); }
}

async function showEditBook(bookId) {
  const data = await api(`/books/${bookId}`);
  const b = data.book;
  openModal(`
    <div class="modal-title">Edit Book</div>
    <div class="form-row">
      <div class="form-group"><label>Title</label><input id="eb-title" value="${b.title}" /></div>
      <div class="form-group"><label>Author</label><input id="eb-author" value="${b.author}" /></div>
    </div>
    <div class="form-row">
      <div class="form-group"><label>Year</label><input id="eb-year" value="${b.publication_year || b.year_published || ''}" /></div>
      <div class="form-group"><label>Total Copies</label><input type="number" id="eb-copies" value="${b.total_copies}" /></div>
    </div>
    <div class="form-group"><label>Description</label><textarea id="eb-desc" rows="3">${b.description || ''}</textarea></div>
    <div class="form-group"><label>Shelf</label><input id="eb-shelf" value="${b.location_shelf || ''}" /></div>
    <button class="btn-primary btn-full" onclick="editBook(${b.id})">Save Changes</button>`);
}

async function editBook(bookId) {
  try {
    await api(`/books/${bookId}`, 'PUT', {
      title: document.getElementById('eb-title').value,
      author: document.getElementById('eb-author').value,
      publication_year: document.getElementById('eb-year').value,
      total_copies: document.getElementById('eb-copies').value,
      description: document.getElementById('eb-desc').value,
      location_shelf: document.getElementById('eb-shelf').value,
    });
    closeModal();
    toast('Book updated!', 'success');
    adminFilterBooks();
  } catch (e) { toast(e.message, 'error'); }
}

async function deleteBook(bookId) {
  if (!confirm('Delete this book? This cannot be undone.')) return;
  try {
    await api(`/books/${bookId}`, 'DELETE');
    toast('Book deleted', 'success');
    adminFilterBooks();
  } catch (e) { toast(e.message, 'error'); }
}

// ─── ADMIN: MANAGE USERS ──────────────────────────────────────────────────────
async function renderManageUsers() {
  const content = document.getElementById('content');
  content.innerHTML = `
    <div class="page">
      <div class="page-header"><div class="page-title">Manage Users</div></div>
      <div class="card">
        <div class="filters-bar">
          <input type="search" id="user-search" placeholder="Search name or email…" oninput="adminFilterUsers()" style="flex:1" />
        </div>
        <div id="users-table"></div>
      </div>
    </div>`;
  adminFilterUsers();
}

async function adminFilterUsers(page = 1) {
  const q = document.getElementById('user-search')?.value || '';
  const data = await api(`/admin/users?page=${page}&q=${encodeURIComponent(q)}`);
  document.getElementById('users-table').innerHTML = `
    <div class="table-wrap"><table>
      <thead><tr><th>Name</th><th>Email</th><th>Active Books</th><th>Fine</th><th>Status</th><th>Actions</th></tr></thead>
      <tbody>
        ${data.users.map(u => `
          <tr>
            <td>${u.name}</td>
            <td>${u.email}</td>
            <td>${u.active_books}</td>
            <td>${u.total_fine > 0 ? `<span style="color:var(--red)">₹${u.total_fine}</span>` : '—'}</td>
            <td><span class="status-badge ${u.is_active ? 'status-returned' : 'status-overdue'}">${u.is_active ? 'Active' : 'Disabled'}</span></td>
            <td style="display:flex;gap:6px">
              <button class="btn-outline btn-sm" onclick="toggleUser(${u.id})">${u.is_active ? 'Disable' : 'Enable'}</button>
              ${u.total_fine > 0 ? `<button class="btn-gold btn-sm" onclick="collectFine(${u.id})">Collect Fine</button>` : ''}
            </td>
          </tr>`).join('')}
      </tbody>
    </table></div>`;
}

async function toggleUser(userId) {
  try {
    const data = await api(`/admin/users/${userId}/toggle`, 'POST');
    toast(`User ${data.is_active ? 'activated' : 'deactivated'}`, 'success');
    adminFilterUsers();
  } catch (e) { toast(e.message, 'error'); }
}

async function collectFine(userId) {
  const txns = await api('/transactions/all?status=overdue');
  const userTxns = txns.transactions.filter(t => t.user_id === userId);
  if (!userTxns.length) return toast('No overdue transactions', 'warning');
  try {
    await api('/admin/fines/pay', 'POST', {
      transaction_id: userTxns[0].id,
      payment_method: 'cash'
    });
    toast('Fine collected!', 'success');
    adminFilterUsers();
  } catch (e) { toast(e.message, 'error'); }
}

// ─── ADMIN: ALL TRANSACTIONS ──────────────────────────────────────────────────
async function renderAllTransactions() {
  const content = document.getElementById('content');
  content.innerHTML = `
    <div class="page">
      <div class="page-header"><div class="page-title">All Transactions</div></div>
      <div class="card">
        <div class="filters-bar">
          <select id="txn-status-filter" onchange="loadAllTxns()">
            <option value="">All Status</option>
            <option value="issued">Issued</option>
            <option value="overdue">Overdue</option>
            <option value="returned">Returned</option>
          </select>
        </div>
        <div id="all-txns-table"></div>
        <div id="all-txns-pag" class="pagination" style="margin-top:16px"></div>
      </div>
    </div>`;
  loadAllTxns();
}

async function loadAllTxns(page = 1) {
  const status = document.getElementById('txn-status-filter')?.value || '';
  const data = await api(`/transactions/all?page=${page}${status ? '&status=' + status : ''}`);
  document.getElementById('all-txns-table').innerHTML = `
    <div class="table-wrap"><table>
      <thead><tr><th>User</th><th>Book</th><th>Issued</th><th>Due</th><th>Returned</th><th>Fine</th><th>Status</th><th>Actions</th></tr></thead>
      <tbody>
        ${data.transactions.map(t => `
          <tr>
            <td>${t.user_name}</td>
            <td>${t.book_title}</td>
            <td>${t.issue_date}</td>
            <td>${t.due_date}</td>
            <td>${t.return_date || '—'}</td>
            <td>${t.fine_amount > 0 ? `₹${t.fine_amount}` : '—'}</td>
            <td><span class="status-badge status-${t.status}">${t.status}</span></td>
            <td>
              ${t.status !== 'returned' ? `<button class="btn-outline btn-sm" onclick="adminReturn(${t.id})">Return</button>` : ''}
              ${t.fine_amount > 0 && !t.fine_paid ? `<button class="btn-gold btn-sm" style="margin-left:4px" onclick="collectFineByTxn(${t.id})">Pay Fine</button>` : ''}
            </td>
          </tr>`).join('')}
      </tbody>
    </table></div>`;

  const pag = document.getElementById('all-txns-pag');
  pag.innerHTML = '';
  for (let i = 1; i <= data.pages; i++) {
    const btn = document.createElement('button');
    btn.className = `page-btn ${i === page ? 'active' : ''}`;
    btn.textContent = i;
    btn.onclick = () => loadAllTxns(i);
    pag.appendChild(btn);
  }
}

async function adminReturn(txnId) {
  try {
    const data = await api('/transactions/return', 'POST', { transaction_id: txnId });
    toast(`Returned. Fine: ₹${data.fine_amount}`, 'success');
    loadAllTxns();
  } catch (e) { toast(e.message, 'error'); }
}

async function collectFineByTxn(txnId) {
  try {
    const data = await api('/admin/fines/pay', 'POST', { transaction_id: txnId, payment_method: 'cash' });
    toast(`Fine collected. Receipt: ${data.receipt}`, 'success');
    loadAllTxns();
  } catch (e) { toast(e.message, 'error'); }
}

// ─── ADMIN: RESERVATIONS ──────────────────────────────────────────────────────
async function renderReservationsAdmin() {
  const content = document.getElementById('content');
  content.innerHTML = `<div class="page"><div class="page-title">Reservations</div>
    <div class="card"><p style="color:var(--gray-400)">Reservation management is integrated with the book return flow. When a book is returned, the first person in the queue is automatically notified.</p></div></div>`;
}

// ─── ADMIN: REPORTS ───────────────────────────────────────────────────────────
async function renderReports() {
  const content = document.getElementById('content');
  try {
    const data = await api('/admin/stats/monthly');
    content.innerHTML = `
      <div class="page">
        <div class="page-title">Reports & Analytics</div>
        <div class="card" style="margin-top:20px">
          <div class="card-title">Monthly Issues Trend</div>
          <div id="chart-container" style="padding:20px">
            <div style="display:flex;align-items:flex-end;gap:8px;height:160px;border-bottom:2px solid var(--gray-200)">
              ${data.data.map(d => {
                const maxCount = Math.max(...data.data.map(x => x.count), 1);
                const h = Math.round((d.count / maxCount) * 140);
                return `<div style="flex:1;display:flex;flex-direction:column;align-items:center;gap:4px">
                  <div style="font-size:0.72rem;color:var(--gray-600)">${d.count}</div>
                  <div style="width:100%;height:${h}px;background:var(--navy-mid);border-radius:4px 4px 0 0;min-height:4px"></div>
                  <div style="font-size:0.68rem;color:var(--gray-400)">${d.month}</div>
                </div>`;
              }).join('')}
            </div>
          </div>
        </div>
        <div class="grid-2">
          <div class="card">
            <div class="card-title">Send Notification to All Users</div>
            <div class="form-group"><label>Title</label><input id="notif-title" placeholder="Notification title" /></div>
            <div class="form-group"><label>Message</label><textarea id="notif-msg" rows="3" placeholder="Enter your message…"></textarea></div>
            <button class="btn-primary" onclick="sendBroadcast()">📣 Send to All</button>
          </div>
          <div class="card">
            <div class="card-title">Quick Actions</div>
            <button class="btn-primary btn-full" style="margin-bottom:10px" onclick="api('/admin/update-overdue','POST').then(d=>toast(d.message,'success'))">
              🔄 Update All Overdue Status
            </button>
            <p style="font-size:0.85rem;color:var(--gray-600)">This updates transaction statuses and calculates fines for all overdue books. The system also runs this automatically daily at 9 AM.</p>
          </div>
        </div>
      </div>`;
  } catch (e) { content.innerHTML = `<p>${e.message}</p>`; }
}

async function sendBroadcast() {
  try {
    const data = await api('/admin/notifications/send', 'POST', {
      title: document.getElementById('notif-title').value,
      message: document.getElementById('notif-msg').value,
    });
    toast(data.message, 'success');
  } catch (e) { toast(e.message, 'error'); }
}

// ─── NOTIFICATIONS ────────────────────────────────────────────────────────────
async function loadNotifications() {
  try {
    const data = await api('/notifications/');
    const badge = document.getElementById('notif-badge');
    if (data.unread_count > 0) {
      badge.textContent = data.unread_count;
      badge.classList.remove('hidden');
    } else {
      badge.classList.add('hidden');
    }
    State.notifications = data.notifications;
  } catch (e) { /* silent */ }
}

function toggleNotifications() {
  const panel = document.getElementById('notif-panel');
  if (panel.classList.toggle('hidden')) return;

  const notifs = State.notifications || [];
  panel.innerHTML = `
    <div class="notif-panel-header">
      <h4>Notifications</h4>
      <button onclick="markAllRead()" style="font-size:0.78rem;color:var(--navy-mid);background:none;border:none;cursor:pointer">Mark all read</button>
    </div>
    ${notifs.length
      ? notifs.map(n => `
        <div class="notif-item ${n.is_read ? '' : 'unread'}">
          <div class="notif-item-title">${n.title}</div>
          <div class="notif-item-msg">${n.message}</div>
          <div class="notif-item-time">${new Date(n.created_at).toLocaleDateString()}</div>
        </div>`).join('')
      : '<p style="padding:20px;color:var(--gray-400)">No notifications</p>'}`;
}

async function markAllRead() {
  try {
    await api('/notifications/read-all', 'POST');
    document.getElementById('notif-badge').classList.add('hidden');
    document.getElementById('notif-panel').classList.add('hidden');
    loadNotifications();
  } catch (e) { /* silent */ }
}

// ─── CHATBOT ──────────────────────────────────────────────────────────────────
function toggleChatbot() {
  document.getElementById('chatbot-widget').classList.toggle('hidden');
}

async function sendChatMessage() {
  const input = document.getElementById('chatbot-input');
  const msg = input.value.trim();
  if (!msg) return;
  input.value = '';

  const messages = document.getElementById('chatbot-messages');

  const userDiv = document.createElement('div');
  userDiv.className = 'user-msg';
  userDiv.textContent = msg;
  messages.appendChild(userDiv);

  const typing = document.createElement('div');
  typing.className = 'bot-msg bot-typing';
  typing.innerHTML = '<span></span><span></span><span></span>';
  messages.appendChild(typing);
  messages.scrollTop = messages.scrollHeight;

  try {
    const data = await api('/chatbot/message', 'POST', {
      message: msg,
      session_id: State.chatSession
    });
    typing.remove();
    const botDiv = document.createElement('div');
    botDiv.className = 'bot-msg';
    botDiv.textContent = data.response;
    messages.appendChild(botDiv);
  } catch (e) {
    typing.remove();
    const errDiv = document.createElement('div');
    errDiv.className = 'bot-msg';
    errDiv.textContent = 'Sorry, I encountered an error. Please try again.';
    messages.appendChild(errDiv);
  }
  messages.scrollTop = messages.scrollHeight;
}

// ─── GLOBAL SEARCH ────────────────────────────────────────────────────────────
function globalSearch(q) {
  clearTimeout(State.searchTimer);
  const dropdown = document.getElementById('search-dropdown');
  if (!q || q.length < 2) { dropdown.classList.add('hidden'); return; }

  State.searchTimer = setTimeout(async () => {
    try {
      const data = await api(`/books?q=${encodeURIComponent(q)}&page=1`);
      if (!data.books.length) { dropdown.classList.add('hidden'); return; }
      dropdown.innerHTML = data.books.slice(0, 6).map(b => `
        <div class="search-result-item" onclick="showBookDetail(${b.id});document.getElementById('global-search').value='';document.getElementById('search-dropdown').classList.add('hidden')">
          <div class="search-result-cover">📖</div>
          <div class="search-result-info">
            <div class="title">${b.title}</div>
            <div class="author">${b.author} • ${b.available_copies > 0 ? '✅ Available' : '❌ Unavailable'}</div>
          </div>
        </div>`).join('');
      dropdown.classList.remove('hidden');
    } catch (e) { dropdown.classList.add('hidden'); }
  }, 350);
}

// Hide search dropdown on outside click
document.addEventListener('click', (e) => {
  if (!e.target.closest('.topbar-search')) {
    document.getElementById('search-dropdown')?.classList.add('hidden');
  }
  if (!e.target.closest('.notif-btn') && !e.target.closest('.notif-panel')) {
    document.getElementById('notif-panel')?.classList.add('hidden');
  }
});

// Enter key on login
document.addEventListener('keydown', (e) => {
  if (e.key === 'Enter') {
    if (document.getElementById('login-form') && !document.getElementById('login-form').classList.contains('hidden')) {
      doLogin();
    }
  }
});

// ─── INIT ─────────────────────────────────────────────────────────────────────
init();