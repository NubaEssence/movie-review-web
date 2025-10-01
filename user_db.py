from sqlalchemy.orm import Session
from database import SessionLocal
from models import User
from tabulate import tabulate

with SessionLocal() as db:
    users = db.query(User).all()
    rows = [(u.id, u.email_or_mobile, u.password) for u in users]

print(tabulate(rows, headers=["ID", "Email/Phone", "Password"], tablefmt="grid"))


