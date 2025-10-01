# databse models
from sqlalchemy import Column, Integer, String
from database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email_or_mobile = Column(String(100), unique=True, index=True, nullable=False)
    password = Column(String(255), nullable=False)

# this model represent user table in database
# when a new user signup, store there email or hash password in this table