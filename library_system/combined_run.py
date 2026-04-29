# combined_run.py
import os, sys
from dotenv import load_dotenv

# Load .env FIRST before anything else
load_dotenv()

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import send_from_directory
from backend.app import create_app

app = create_app('development')

BASE     = os.path.dirname(os.path.abspath(__file__))
FRONTEND = os.path.join(BASE, 'frontend')

@app.route('/shared/<path:path>')
def shared(path):
    return send_from_directory(os.path.join(FRONTEND, 'shared'), path)

@app.route('/user/<path:path>')
def user_files(path):
    return send_from_directory(os.path.join(FRONTEND, 'user'), path)

@app.route('/admin/<path:path>')
def admin_files(path):
    return send_from_directory(os.path.join(FRONTEND, 'admin'), path)

@app.route('/frontend/<path:path>')
def frontend_files(path):
    return send_from_directory(FRONTEND, path)

@app.route('/')
def index():
    return send_from_directory(FRONTEND, 'index.html')

if __name__ == '__main__':
    print("=" * 55)
    print("  CloudLib - Library Management System")
    print("  Admin : http://127.0.0.1:5000/frontend/admin/login.html")
    print("  User  : http://127.0.0.1:5000/frontend/user/login.html")
    print("  Login : admin@library.com / Admin@1234")
    print("=" * 55)
    app.run(debug=False, port=5000, host='127.0.0.1')