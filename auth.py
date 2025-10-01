from fastapi import APIRouter, Depends, HTTPException, Request, Header
from fastapi.responses import JSONResponse, RedirectResponse
from sqlalchemy.orm import Session
from passlib.context import CryptContext
from jose import jwt, JWTError
from datetime import datetime, timedelta
from fastapi.templating import Jinja2Templates
from fastapi import Form
from database import SessionLocal
from fastapi import Request, Header
from models import User
from dotenv import load_dotenv
import os

load_dotenv() 

templates = Jinja2Templates(directory="templates")

# setup and configuration
SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = os.getenv("ALGORITHM")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES"))

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
router = APIRouter(prefix="/auth", tags=["auth"])

# database connection with depends(gives a temporary connection to the database for each request and close it automatically)
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# jwt helper functions
# creates token for the user that expire after sometime
def create_access_token(data: dict, expires_delta: timedelta | None = None):
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

# reads the token and return the user info if the token is walid
def get_current_user(request: Request, authorization: str | None = Header(None)):
    token = request.cookies.get("access_token") or authorization
    if not token:
        return None
    if token.startswith("Bearer "):
        token = token[7:]
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return {"email_or_mobile": payload.get("sub"), "user_id": payload.get("user_id")}
    except JWTError:
        return None

#  protect certain routes so logged in user can access them
def require_auth(user=Depends(get_current_user)):
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return user


# signup route(Accepts email or mobile and password via a form)
@router.post("/signup")
def signup(
    request: Request,
    email_or_mobile: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db) # fastapi automatically open and close the DB connection for each request
):
    # Check if user already exists in the database
    existing_user = db.query(User).filter(User.email_or_mobile == email_or_mobile).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="User already exists")

    # Hash password and create user
    hashed_password = pwd_context.hash(password)
    db_user = User(email_or_mobile=email_or_mobile, password=hashed_password)
    db.add(db_user)
    db.commit()
    db.refresh(db_user)

    # sends a json response for api clintes
    if "application/json" in request.headers.get("accept", ""):
        return JSONResponse({"message": "Signup successful", "email_or_mobile": email_or_mobile})
    
    # Otherwise, redirect browser user to login page
    response = RedirectResponse(url="/login", status_code=303)
    response.set_cookie("signup_message", "Signup successful", max_age=10, path="/")
    return response

# login route
@router.post("/login")
def login(
    request: Request,
    email_or_mobile: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.email_or_mobile == email_or_mobile).first()

    # If user not found or password incorrect
    if not user or not pwd_context.verify(password, user.password):
        # Check if the request comes from browser (HTML form) or API client
        if "application/json" in request.headers.get("accept", ""):
            return JSONResponse(status_code=401, content={"error": "Invalid credentials"})
        return templates.TemplateResponse("login.html", {"request": request, "error": "Invalid credentials"})

    # User authenticated, create access token
    access_token = create_access_token({"sub": user.email_or_mobile, "user_id": user.id})

    # If API client expects JSON
    if "application/json" in request.headers.get("accept", ""):
        return JSONResponse(content={"message": "Logged in successfully", "access_token": access_token})

    # Otherwise, redirect for browser users to home page
    response = RedirectResponse("/", status_code=303)
    response.set_cookie(key="access_token", value=access_token, httponly=True)
    return response

# the logout routs delete the JWT token from cookies so the user is logged out
@router.post("/logout")
def logout(request: Request):
    # Get token from cookie
    token = request.cookies.get("access_token")
    user_email = None

    if token:
        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
            user_email = payload.get("sub")  # email or mobile
        except JWTError:
            user_email = None

    # Delete access_token 
    message = f"User {user_email} logged out successfully" if user_email else "Logged out successfully"
    
    response = JSONResponse({"message": message})
    response.delete_cookie("access_token")
    return response