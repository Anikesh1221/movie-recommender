const $ = (id) => document.getElementById(id);

function el(tag, className, text) {
  const node = document.createElement(tag);
  node.className = className;
  if (text) node.textContent = text;
  return node;
}

async function getJSON(url) {
  const res = await fetch(url);
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || "Kuch gadbad ho gayi.");
  return data;
}

// Background collage
async function buildWall() {
  let posters = [];
  try { posters = await getJSON("/api/wall"); } catch {}
  for (let c = 0; c < 9; c++) {
    const column = el("div", "column");
    const tiles = Array.from({ length: 6 }, (_, r) => posters[(c * 6 + r) % posters.length]);
    // do baar add kiya taaki loop seamless lage
    [...tiles, ...tiles].forEach((url) => {
      const tile = el("div", "tile");
      if (url) tile.style.backgroundImage = `url(${url})`;
      column.append(tile);
    });
    $("wall").append(column);
  }
}

async function loadTitles() {
  const titles = await getJSON("/api/movies");
  $("titles").append(...titles.map((t) => new Option(t)));
}

async function recommend(title) {
  const button = document.querySelector("form button");
  button.disabled = true;
  $("status").textContent = "Movies dhoondh rahe hain...";
  $("results").replaceChildren();
  try {
    const movies = await getJSON("/api/recommend?title=" + encodeURIComponent(title));
    movies.forEach((m) => {
      const card = el("button", "card");
      const poster = el("div", "tile", m.poster ? "" : "Poster nahi mila");
      if (m.poster) poster.style.backgroundImage = `url(${m.poster})`;
      card.append(poster, el("strong", "", m.title));
      if (m.rating) card.append(el("small", "", `★ ${m.rating}  ${m.year}`));
      card.onclick = () => { $("search").value = m.title; recommend(m.title); };
      $("results").append(card);
    });
    $("status").textContent = `"${title}" jaisi movies. Kisi poster pe click karke aur dekho.`;
  } catch (err) {
    $("status").textContent = err.message;
  } finally {
    button.disabled = false;
  }
}

$("form").addEventListener("submit", (e) => {
  e.preventDefault();
  recommend($("search").value);
});

buildWall();
loadTitles();
