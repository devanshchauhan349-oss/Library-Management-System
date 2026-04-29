"""
wsgi.py – Production WSGI entry point
Usage:  gunicorn wsgi:application --workers 4 --bind 0.0.0.0:5000
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from backend.app import create_app
application = create_app('production')
