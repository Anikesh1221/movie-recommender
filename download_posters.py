from pathlib import Path
import requests
from main import tmdb, img

folder = Path("static/posters")
folder.mkdir(exist_ok=True)

count = 0
for page in (1, 2, 3):
    for m in tmdb("movie/popular", page=page).get("results", []):
        if not m.get("poster_path"):
            continue
        for attempt in range(3):
            try:
                r = requests.get(img(m["poster_path"]), timeout=10)
                r.raise_for_status()
                (folder / f"{m['id']}.jpg").write_bytes(r.content)
                count += 1
                break
            except requests.RequestException:
                pass

print("Posters download hue:", count)