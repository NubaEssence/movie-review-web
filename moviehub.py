from fastapi import FastAPI, Request, Form, Depends, HTTPException, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware
from sqlalchemy.orm import Session
import requests
from auth import get_current_user, require_auth
from auth import router as auth_router
from database import SessionLocal
from jose import jwt, JWTError
from fastapi.responses import JSONResponse


# APP SETUP
app = FastAPI()
app.add_middleware(SessionMiddleware, secret_key="SECRET_KEY")
templates = Jinja2Templates(directory="templates")

app.include_router(auth_router)

# TMDB API
API_KEY = "5c548eeabccb49c39efd6f8ba6a4e939"
BASE_URL = "https://api.themoviedb.org/3"


# SIGNUP & LOGIN (forms)
@app.get("/signup", response_class=HTMLResponse)
def signup_form(request: Request):
    return templates.TemplateResponse("signup.html", {"request": request, "error": ""})

@app.get("/login", response_class=HTMLResponse)
def login_form(request: Request):
    return templates.TemplateResponse("login.html", {"request": request, "error": ""})

# LOGOUT PAGE
@app.get("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse("/login", status_code=302)

# HOME PAGE(this ensures user cannot see the home page befor logging in)
@app.get("/", response_class=HTMLResponse)
def home(request: Request, user: dict = Depends(get_current_user)):
    if not user:
        # Set a cookie with the message
        response = RedirectResponse("/login", status_code=303)
        response.set_cookie("login_message", "Please login first to access Home", max_age=10, path="/")
        return response

    categories = {
        "Popular": f"{BASE_URL}/movie/popular?api_key={API_KEY}&language=en-US&page=1",
        "Top Rated": f"{BASE_URL}/movie/top_rated?api_key={API_KEY}&language=en-US&page=1",
        "Upcoming": f"{BASE_URL}/movie/upcoming?api_key={API_KEY}&language=en-US&page=1",
        "Action": f"{BASE_URL}/discover/movie?api_key={API_KEY}&with_genres=28",
        "Adventure": f"{BASE_URL}/discover/movie?api_key={API_KEY}&with_genres=12",
        "Animation": f"{BASE_URL}/discover/movie?api_key={API_KEY}&with_genres=16",
        "Comedy": f"{BASE_URL}/discover/movie?api_key={API_KEY}&with_genres=35",
        "Crime": f"{BASE_URL}/discover/movie?api_key={API_KEY}&with_genres=80",
        "Documentary": f"{BASE_URL}/discover/movie?api_key={API_KEY}&with_genres=99"
    }

    all_movies = {}
    for cat, url in categories.items():
        try:
            all_movies[cat] = requests.get(url, timeout=5).json().get("results", [])
        except:
            all_movies[cat] = []

    return templates.TemplateResponse(
        "index.html",
        {"request": request, "all_movies": all_movies, "user_logged_in": True}
    )

# MOVIE DETAIL
@app.get("/movie/{movie_id}", response_class=HTMLResponse)
def movie_detail(request: Request, movie_id: int):
    movie_url = f"{BASE_URL}/movie/{movie_id}?api_key={API_KEY}&append_to_response=videos,images,credits,reviews"
    movie = {}
    try:
        resp = requests.get(movie_url, timeout=5)
        if resp.status_code == 200:
            movie = resp.json()
    except:
        pass

    movie.setdefault("vote_average", 0)
    movie.setdefault("title", "No title")
    movie.setdefault("overview", "No overview available")
    movie.setdefault("poster_path", "")
    
    return templates.TemplateResponse("detail.html", {"request": request, "movie": movie})


# SEARCH
@app.get("/search", response_class=HTMLResponse)
def search_get(request: Request, query: str = ""):
    results = []
    if query:
        search_url = f"{BASE_URL}/search/movie?api_key={API_KEY}&query={query}"
        try:
            results = requests.get(search_url).json().get("results", [])
        except:
            results = []
    return templates.TemplateResponse("search.html", {"request": request, "results": results, "query": query})

# RUN
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("moviehub:app", host="127.0.0.1", port=8000, reload=True)









