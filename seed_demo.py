"""
Creates a demo user in the database.
Run: python seed_demo.py  (from backend/ directory)
"""
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from app.database import init_db, SessionLocal, User
from app.auth import hash_password

init_db()
db = SessionLocal()

EMAIL = "demo@copyguard.ai"
USERNAME = "demo"
PASSWORD = "demo123"

existing = db.query(User).filter(User.email == EMAIL).first()
if existing:
    print(f"Demo user already exists — email: {EMAIL}  password: {PASSWORD}")
else:
    user = User(email=EMAIL, username=USERNAME, hashed_password=hash_password(PASSWORD))
    db.add(user)
    db.commit()
    print(f"Demo user created!")
    print(f"  Email:    {EMAIL}")
    print(f"  Password: {PASSWORD}")

db.close()
