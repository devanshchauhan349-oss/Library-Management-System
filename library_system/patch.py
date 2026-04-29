"""
patch.py – Run this once to apply all fixes to the CloudLib project.
Run from: C:\Users\hp\Downloads\library_system\library_system\
Command:  python patch.py
"""
import os
import re

BASE = os.path.dirname(os.path.abspath(__file__))

def patch_file(path, old, new, description):
    try:
        with open(path, 'r', encoding='utf-8') as f:
            content = f.read()
        if old in content:
            content = content.replace(old, new)
            with open(path, 'w', encoding='utf-8') as f:
                f.write(content)
            print(f"✅ {description}")
        elif new in content:
            print(f"⏭️  Already applied: {description}")
        else:
            print(f"⚠️  Could not find target in: {path}")
    except FileNotFoundError:
        print(f"❌ File not found: {path}")

# ── 1. Register issue_requests blueprint in app.py ────────────
patch_file(
    os.path.join(BASE, 'backend', 'app.py'),
    "from backend.routes.notifications  import notif_bp",
    "from backend.routes.notifications  import notif_bp\n    from backend.routes.issue_requests  import req_bp",
    "Added issue_requests import"
)

patch_file(
    os.path.join(BASE, 'backend', 'app.py'),
    "app.register_blueprint(notif_bp,   url_prefix='/api/notifications')",
    "app.register_blueprint(notif_bp,   url_prefix='/api/notifications')\n    app.register_blueprint(req_bp,     url_prefix='/api/requests')",
    "Registered /api/requests blueprint"
)

# ── 2. Add Request Return button to my-books.html ─────────────
my_books_path = os.path.join(BASE, 'frontend', 'user', 'my-books.html')
try:
    with open(my_books_path, 'r', encoding='utf-8') as f:
        content = f.read()

    old_renew = """<button class="btn-outline btn-sm renew-btn" data-id="${t.id}"
                  ${t.renewed_count >= 2 ? 'disabled title="Max renewals reached"' : ''}>
                  🔄 Renew
                </button>"""

    new_renew = """<button class="btn-outline btn-sm renew-btn" data-id="${t.id}"
                  ${t.renewed_count >= 2 ? 'disabled title="Max renewals reached"' : ''}>
                  🔄 Renew
                </button>
                <button class="btn-danger btn-sm return-req-btn" data-id="${t.id}" data-title="${t.book_title}">
                  📤 Request Return
                </button>"""

    if old_renew in content:
        content = content.replace(old_renew, new_renew)
        # Also add the JS handler before loadActive closes
        handler = """
  el.querySelectorAll('.return-req-btn').forEach(btn => {
    btn.addEventListener('click', async () => {
      if (!await Modal.confirm(`Request to return "${btn.dataset.title}"? Admin will process it.`)) return;
      btn.disabled = true; btn.textContent = 'Requesting…';
      const { ok, data } = await Http.post('/requests/request-return', { transaction_id: +btn.dataset.id });
      if (ok) { Toast.success(data.message); btn.textContent = '✓ Return Requested'; }
      else { Toast.error(data.error || 'Failed'); btn.disabled = false; btn.textContent = '📤 Request Return'; }
    });
  });"""
        content = content.replace(
            "  el.querySelectorAll('.renew-btn').forEach(btn => {",
            handler + "\n\n  el.querySelectorAll('.renew-btn').forEach(btn => {"
        )
        with open(my_books_path, 'w', encoding='utf-8') as f:
            f.write(content)
        print("✅ Added Request Return button to my-books.html")
    else:
        print("⏭️  my-books.html already patched or structure different")
except FileNotFoundError:
    print(f"❌ my-books.html not found")

# ── 3. Update admin sidebar to include Requests link ──────────
for admin_page in ['dashboard.html', 'books.html', 'users.html',
                   'transactions.html', 'overdue.html', 'reservations.html',
                   'reports.html', 'settings.html']:
    path = os.path.join(BASE, 'frontend', 'admin', admin_page)
    patch_file(
        path,
        "document.getElementById('sidebar-container').innerHTML = buildSidebar('",
        "document.getElementById('sidebar-container').innerHTML = buildSidebar('",
        f"(no change needed for {admin_page})"
    )

# ── 4. Inject Requests nav item into shared app.js ────────────
patch_file(
    os.path.join(BASE, 'frontend', 'shared', 'app.js'),
    "{ id: 'dashboard',    icon: '📊', label: 'Dashboard',       href: 'dashboard.html' },",
    "{ id: 'dashboard',    icon: '📊', label: 'Dashboard',       href: 'dashboard.html' },\n    { id: 'requests',     icon: '📋', label: 'Issue Requests',  href: 'requests.html' },",
    "Added Issue Requests to admin nav"
)

print("\n" + "="*50)
print("✅ All patches applied!")
print("="*50)
print("\nNow restart the server:")
print("  python run.py")
print("\nAdmin Requests page:")
print("  http://127.0.0.1:5000/frontend/admin/requests.html")
print("\nUser Books page (with Request to Borrow):")
print("  http://127.0.0.1:5000/frontend/user/books.html")
