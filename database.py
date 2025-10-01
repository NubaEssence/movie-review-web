# databse connection
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# using SQLAlchemy to connect a SQLite database
DATABASE_URL = "sqlite:///./moviehub.db" 

# engine creates the connection, and sesionlocal gives temporary session for each request
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# base class for my models(tabels)
Base = declarative_base()







