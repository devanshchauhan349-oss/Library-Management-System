files = [
    'backend/routes/auth.py',
    'backend/routes/transactions.py',
    'backend/routes/notifications.py',
    'backend/routes/reservations.py',
    'backend/routes/issue_requests.py',
    'backend/routes/recommendations.py',
    'backend/routes/books.py',
    'backend/routes/admin.py',
]

for path in files:
    try:
        with open(path, 'r') as f:
            c = f.read()
        c = c.replace('identity=user.id,', 'identity=str(user.id),')
        c = c.replace('uid = get_jwt_identity()', 'uid = int(get_jwt_identity())')
        c = c.replace('uid  = get_jwt_identity()', 'uid  = int(get_jwt_identity())')
        c = c.replace('admin_id = get_jwt_identity()', 'admin_id = int(get_jwt_identity())')
        with open(path, 'w') as f:
            f.write(c)
        print('Fixed: ' + path)
    except FileNotFoundError:
        print('Skipped: ' + path)

print('All done!')