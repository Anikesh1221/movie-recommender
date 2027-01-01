import os, pickle
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from dotenv import load_dotenv
import pandas as pd
import requests
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

BASE = Path(__file__).parent
load_dotenv(Path(__file__).parent / ".env")
API_KEY = os.getenv("TMDB_API_KEY", "")
session = requests.Session()
cache = {}

with open(BASE / "movies_dict.pkl", "rb") as f:
    movies = pd.DataFrame(pickle.load(f)).reset_index(drop=True)
with open(BASE / "similarity.pkl", "rb") as f:
    similarity = pickle.load(f)

app = FastAPI()
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")


def tmdb(path, **params):
    for attempt in range(4):
        try:
            r = requests.get(f"https://api.themoviedb.org/3/{path}",
                             params={"api_key": API_KEY, **params}, timeout=10)
            r.raise_for_status()
            return r.json()
        except requests.RequestException as e:
            print("TMDB fail:", path, type(e).__name__)
    return {}


def img(path):
    return f"https://image.tmdb.org/t/p/w342{path}" if path else None


def details(i):
    row = movies.iloc[i]
    movie_id = int(row["movie_id"])
    if movie_id not in cache:
        data = tmdb(f"movie/{movie_id}")
        if not data:  # fail hua to cache mat karo
            return {"title": row["title"], "poster": None, "year": "", "rating": None}
        cache[movie_id] = {
            "poster": img(data.get("poster_path")),
            "year": (data.get("release_date") or "")[:4],
            "rating": round(data.get("vote_average") or 0, 1),
        }
    return {"title": row["title"], **cache[movie_id]}


@app.get("/")
def home():
    return FileResponse(BASE / "static" / "index.html")


@app.get("/api/movies")
def movie_titles():
    return movies["title"].tolist()


@app.get("/api/wall")
def wall():
    return [f"/static/posters/{p.name}" for p in (BASE / "static" / "posters").glob("*.jpg")]


@app.get("/api/recommend")
def recommend(title: str):
    matches = movies.index[movies["title"].str.lower() == title.strip().lower()]
    if len(matches) == 0:
        raise HTTPException(404, "Movie nahi mili. List se select karo.")
    idx = matches[0]
    ranked = sorted(enumerate(similarity[idx]), key=lambda x: x[1], reverse=True)
    top = [i for i, _ in ranked if i != idx][:5]
    with ThreadPoolExecutor(5) as pool:
        return list(pool.map(details, top))
