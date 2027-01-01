import os, pickle
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
import requests
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

BASE = Path(__file__).parent
load_dotenv(BASE / ".env")
API_KEY = os.getenv("TMDB_API_KEY", "")
cache = {}

with open(BASE / "movies_dict.pkl", "rb") as f:
    movies = pd.DataFrame(pickle.load(f)).reset_index(drop=True)
with open(BASE / "neighbors.pkl", "rb") as f:
    neighbors = pickle.load(f)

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
        if not data:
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
    with ThreadPoolExecutor(5) as pool:
        return list(pool.map(details, neighbors[matches[0]]))