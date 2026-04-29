# config.py  — place at D:\Mini Project\library_system\config.py

import os
from urllib.parse import quote_plus

class Config:
    SECRET_KEY                     = os.environ.get('SECRET_KEY') or 'fallback-secret-key'
    JWT_SECRET_KEY                 = os.environ.get('JWT_SECRET_KEY') or 'fallback-jwt-key'
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Mail
    MAIL_SERVER         = os.environ.get('MAIL_SERVER', 'smtp.gmail.com')
    MAIL_PORT           = int(os.environ.get('MAIL_PORT', 587))
    MAIL_USE_TLS        = True
    MAIL_USERNAME       = os.environ.get('MAIL_USERNAME')
    MAIL_PASSWORD       = os.environ.get('MAIL_PASSWORD')
    MAIL_DEFAULT_SENDER = os.environ.get('MAIL_USERNAME')

    # Upload folder
    UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uploads')

    # Library business rules
    FINE_PER_DAY         = float(os.environ.get('FINE_PER_DAY', 2.00))
    LOAN_PERIOD_DAYS     = int(os.environ.get('LOAN_PERIOD_DAYS', 14))
    MAX_BOOKS_PER_USER   = int(os.environ.get('MAX_BOOKS_PER_USER', 3))
    RESERVATION_EXPIRY_H = int(os.environ.get('RESERVATION_EXPIRY_H', 48))
    REMINDER_DAYS_BEFORE = int(os.environ.get('REMINDER_DAYS_BEFORE', 2))
    MAX_RENEWALS         = int(os.environ.get('MAX_RENEWALS', 2))


def _build_db_uri(db_name=None):
    user     = os.environ.get('DB_USER', 'root')
    password = quote_plus(os.environ.get('DB_PASSWORD', ''))  # ✅ encodes @ and special chars
    host     = os.environ.get('DB_HOST', 'localhost')
    port     = os.environ.get('DB_PORT', '3306')
    name     = db_name or os.environ.get('DB_NAME', 'library_db')
    return f"mysql+pymysql://{user}:{password}@{host}:{port}/{name}"


class DevelopmentConfig(Config):
    DEBUG                   = True
    SQLALCHEMY_DATABASE_URI = _build_db_uri()


class ProductionConfig(Config):
    DEBUG                   = False
    SQLALCHEMY_DATABASE_URI = _build_db_uri()


class TestingConfig(Config):
    TESTING                 = True
    SQLALCHEMY_DATABASE_URI = _build_db_uri('library_db_test')


config = {
    'development': DevelopmentConfig,
    'production':  ProductionConfig,
    'testing':     TestingConfig,
    'default':     DevelopmentConfig
}