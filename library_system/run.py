"""
run.py – Development server entry point
Usage:  python run.py
"""
import os
import sys

# Make sure the project root is on the path
sys.path.insert(0, os.path.dirname(__file__))

from backend.app import create_app

app = create_app(os.environ.get('FLASK_ENV', 'development'))

if __name__ == '__main__':
    print("=" * 60)
    print("  CloudLib – Library Management System")
    print("=" * 60)
    print(f"  Frontend : http://localhost:5000/frontend/index.html")
    print(f"  Admin    : http://localhost:5000/frontend/admin/login.html")
    print(f"  API Docs : http://localhost:5000/api/")
    print(f"  Default admin: admin@library.com / Admin@1234")
    print("=" * 60)
    app.run(
        host='0.0.0.0',
        port=int(os.environ.get('PORT', 5000)),
        debug=os.environ.get('FLASK_ENV') == 'development'
    )
