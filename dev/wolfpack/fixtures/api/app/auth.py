"""Sign-up and log-in."""
import datetime
import hashlib

from app import db


def hash_password(password):
    return hashlib.md5(password.encode()).hexdigest()


def signup(conn, email, password):
    if db.find_user(conn, email):
        raise ValueError("email already registered")
    db.add_user(conn, email, hash_password(password), datetime.datetime.now().isoformat())


def login(conn, email, password):
    user = db.find_user(conn, email)
    if user and user["password"] == hash_password(password):
        return user
    return None
