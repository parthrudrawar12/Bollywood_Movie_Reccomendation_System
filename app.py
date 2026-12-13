"""Filmi Sifarish - Bollywood movie recommender (Streamlit front end, cinematic redesign).

Run:  streamlit run app.py
Uses the scikit-learn artifacts saved by Bollywood_Movie_Recommender.ipynb (models/*.pkl).

Background image: save any image as  background.jpg  (or .png / .webp) next to this file,
or upload one from the sidebar. Without an image, an original cinema-style artwork is used.
"""
import base64
import os
import random
from html import escape as esc
from pathlib import Path
from urllib.parse import quote

import joblib
import requests
import streamlit as st

BASE = Path(__file__).parent
MODELS = BASE / "models"

st.set_page_config(page_title="Bollywood Movie Recommendation", page_icon="🎬", layout="wide")


# ----------------------------------------------------------------------------- background
def image_to_data_uri(data: bytes, ext: str) -> str:
    mime = "jpeg" if ext in ("jpg", "jpeg") else ext
    return f"data:image/{mime};base64," + base64.b64encode(data).decode()


def find_background():
    for ext in ("jpg", "jpeg", "png", "webp"):
        p = BASE / f"Bollywood Movie Recommendation Dreams.{ext}"
        if p.exists():
            return image_to_data_uri(p.read_bytes(), ext)
    return None


# original mandala / rangoli tile (gold line art), used when no image is supplied
_PETAL = "<ellipse cx='110' cy='62' rx='11' ry='30'/>"
_MANDALA = (
    "<svg xmlns='http://www.w3.org/2000/svg' width='220' height='220' viewBox='0 0 220 220' "
    "fill='none' stroke='#f4a300' stroke-width='1.2' opacity='.5'>"
    "<circle cx='110' cy='110' r='96'/><circle cx='110' cy='110' r='20'/><circle cx='110' cy='110' r='44'/>"
    + "".join(f"<g transform='rotate({a} 110 110)'>{_PETAL}</g>" for a in range(0, 360, 30))
    + "</svg>"
)
MANDALA_URI = "data:image/svg+xml;utf8," + quote(_MANDALA)

# ----------------------------------------------------------------------------- sidebar (needs to run before CSS)
with st.sidebar:
    st.markdown("### 🖼️ Background")
    up = st.file_uploader("Upload your own image (If You Interested" "optional)", type=["jpg", "jpeg", "png", "webp"])
    dim = st.slider("Image darkness", 0.4, 0.95, 0.78, 0.01)
    st.caption("Or save it as `background.jpg` next to app.py.")
    st.markdown("---")

if up is not None:
    bg_image = image_to_data_uri(up.getvalue(), up.name.rsplit(".", 1)[-1].lower())
else:
    bg_image = find_background()

if bg_image:
    BG = (f"linear-gradient(rgba(29,11,22,{dim - .12:.2f}), rgba(22,8,18,{min(dim + .12, .98):.2f})), "
          f"url('{bg_image}') center / cover fixed")
else:
    BG = (
        "radial-gradient(ellipse 70% 45% at 50% -8%, rgba(244,163,0,.40), transparent 70%), "
        "radial-gradient(ellipse 45% 40% at 0% 100%, rgba(224,69,123,.30), transparent 70%), "
        "radial-gradient(ellipse 45% 40% at 100% 100%, rgba(244,163,0,.18), transparent 70%), "
        f"url(\"{MANDALA_URI}\") center top / 220px 220px repeat, "
        "linear-gradient(180deg, #2a0f20 0%, #1d0b16 55%, #120610 100%)"
    )

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Yatra+One&family=Mukta:wght@400;600;700&display=swap');
:root { --bg:#1d0b16; --surface:rgba(46,20,36,.88); --line:#5a2b44; --gold:#f4a300; --rose:#e0457b; --text:#f6ead9; --muted:#d3bdb0; }
html, body, [data-testid="stAppViewContainer"] { background: __BG__; color: var(--text); font-family: 'Mukta', sans-serif; }
[data-testid="stHeader"] { background: transparent; }
[data-testid="stSidebar"] { background: rgba(16,6,13,.94); border-right: 1px solid var(--line); }
[data-testid="stSidebar"] * { color: var(--text); }
.block-container { padding-top: 1rem; max-width: 1250px; }

.filmstrip { height: 30px; background: #0b0409; border-radius: 4px; position: relative; margin-bottom: 4px; }
.filmstrip::after { content: ""; position: absolute; inset: 8px 0; background: repeating-linear-gradient(90deg, rgba(246,234,217,.55) 0 16px, transparent 16px 36px); border-radius: 2px; }
.bulbs { height: 12px; margin-bottom: 14px; background: radial-gradient(circle, #ffd45a 0 3.5px, rgba(255,212,90,.25) 4px, transparent 6px) 0 50% / 30px 12px repeat-x; }

.hero { text-align: center; padding: 26px 18px 18px; margin-bottom: 10px; border: 1px solid var(--line); border-radius: 10px;
  background: linear-gradient(180deg, rgba(20,7,15,.72), rgba(46,20,36,.55)); backdrop-filter: blur(6px); }
.hero .clap { font-size: 2.2rem; }
h1.title { font-family: 'Yatra One', serif; font-size: clamp(2.4rem, 7vw, 4.6rem); line-height: 1.05; margin: .1rem 0 0; color: var(--gold);
  text-shadow: 0 0 24px rgba(244,163,0,.45), 0 3px 0 #7a3a00; letter-spacing: 1px; }
p.sub { font-size: 1.2rem; color: var(--muted); margin: .5rem 0 0; }

.pick { background: var(--surface); border: 1px solid var(--line); border-left: 6px solid var(--gold); border-radius: 6px; padding: 16px 20px; margin: 14px 0 22px; backdrop-filter: blur(4px); }
.pick .lbl { font-size: .8rem; letter-spacing: 2px; text-transform: uppercase; color: var(--gold); }
.pick h3 { font-family: 'Yatra One', serif; font-weight: 400; margin: 2px 0 6px; color: var(--text); font-size: 1.7rem; }
.pick p { margin: 3px 0; color: var(--muted); }
h2.sec { font-family: 'Yatra One', serif; font-weight: 400; color: var(--gold); margin: .2rem 0 .8rem; }

.chip { display: inline-block; margin: 2px 4px 2px 0; padding: 1px 10px; border-radius: 999px; font-size: .78rem; border: 1px solid var(--gold); color: var(--gold); }
.card { position: relative; background: var(--surface); border: 1px solid var(--line); border-radius: 6px; overflow: hidden; height: 100%; margin-bottom: 14px; backdrop-filter: blur(4px); }
.poster { aspect-ratio: 2/3; width: 100%; object-fit: cover; display: block; }
.noposter { aspect-ratio: 2/3; display: flex; align-items: center; justify-content: center; text-align: center; padding: 14px;
  font-family: 'Yatra One', serif; font-size: 1.25rem; color: var(--text); background: linear-gradient(160deg, #7a1838, #2e1424 70%); }
.rank { position: absolute; top: 8px; left: 8px; background: var(--gold); color: #2a0a14; font-weight: 800; font-size: .85rem; padding: 2px 9px; border-radius: 3px; box-shadow: 0 2px 6px rgba(0,0,0,.5); }
.meta { padding: 10px 12px 14px; }
.meta .t { font-weight: 700; font-size: 1.02rem; line-height: 1.25; }
.meta .g { color: var(--muted); font-size: .88rem; margin-top: 4px; }
.meta .m { font-size: .86rem; margin-top: 6px; }
.badge { display: inline-block; padding: 1px 8px; border-radius: 3px; font-size: .78rem; font-weight: 600; background: var(--gold); color: #2a0a14; }
.badge.flop { background: var(--rose); color: #fff; }
.badge.mid { background: #7a5a6b; color: #fff; }
.bar { height: 5px; background: var(--line); margin-top: 8px; border-radius: 2px; }
.bar > span { display: block; height: 100%; background: linear-gradient(90deg, var(--rose), var(--gold)); border-radius: 2px; }
.footer { text-align: center; color: var(--muted); font-size: .85rem; margin: 26px 0 6px; opacity: .8; }

div.stButton > button { background: var(--gold); color: #2a0a14; font-weight: 700; border: 0; border-radius: 4px; padding: .55rem 1.4rem; }
div.stButton > button:hover { background: #ffc233; color: #2a0a14; }
div.stButton > button:focus-visible { outline: 3px solid var(--text); outline-offset: 2px; }
@media (prefers-reduced-motion: no-preference) {
  div.stButton > button { transition: background .15s; }
  .card { transition: transform .18s, box-shadow .18s; }
  .card:hover { transform: translateY(-5px); box-shadow: 0 12px 26px rgba(0,0,0,.5), 0 0 0 1px var(--gold); }
  .bulbs { animation: twinkle 2.4s ease-in-out infinite; }
  @keyframes twinkle { 0%, 100% { opacity: 1; } 50% { opacity: .55; } }
}
</style>
"""
st.markdown(CSS.replace("__BG__", BG), unsafe_allow_html=True)


# ----------------------------------------------------------------------------- model
@st.cache_resource(show_spinner="Loading model...")
def load_artifacts():
    movies = joblib.load(MODELS / "movies.pkl")
    matrix = joblib.load(MODELS / "tfidf_matrix.pkl")
    knn = joblib.load(MODELS / "knn_model.pkl")
    return movies, matrix, knn


@st.cache_data(show_spinner=False, ttl=86400)
def fetch_poster(title, year, api_key):
    """TMDB poster if a key is given, otherwise Wikipedia (no key needed)."""
    try:
        if api_key:
            r = requests.get(
                "https://api.themoviedb.org/3/search/movie",
                params={"api_key": api_key, "query": title.split(":")[0], "year": int(year)},
                timeout=6,
            )
            for hit in r.json().get("results", []):
                if hit.get("poster_path"):
                    return "https://image.tmdb.org/t/p/w342" + hit["poster_path"]
            return None
        r = requests.get(
            "https://en.wikipedia.org/w/api.php",
            params={
                "action": "query", "format": "json", "generator": "search",
                "gsrsearch": f"{title} {int(year)} Hindi film", "gsrlimit": 1,
                "prop": "pageimages", "piprop": "thumbnail", "pithumbsize": 342,
            },
            headers={"User-Agent": "FilmiSifarish/1.0 (student project)"},
            timeout=6,
        )
        pages = r.json().get("query", {}).get("pages", {})
        for page in pages.values():
            if "thumbnail" in page:
                return page["thumbnail"]["source"]
    except Exception:
        return None
    return None


def recommend(movies, matrix, knn, idx, n, hit_weight, same_genre, year_range):
    dist, nbrs = knn.kneighbors(matrix[idx], n_neighbors=min(len(movies), 101))
    out = movies.iloc[nbrs[0][1:]].copy()
    out["similarity"] = 1 - dist[0][1:]
    if same_genre:
        first = str(movies.iloc[idx]["genre"]).split("|")[0].strip()
        out = out[out["genre"].astype(str).str.contains(first, regex=False, na=False)]
    out = out[out["releaseYear"].between(*year_range)]
    out["score"] = out["similarity"] + hit_weight * out["hitFlop"] / 9
    return out.sort_values("score", ascending=False).head(n)


def badge(row):
    h = int(row["hitFlop"])
    cls = "" if h >= 5 else ("flop" if h <= 2 else "mid")
    return f'<span class="badge {cls}">{esc(str(row["verdict"]))}</span>'


def chips(genre):
    return "".join(f'<span class="chip">{esc(g.strip())}</span>' for g in str(genre).split("|") if g.strip())


movies, matrix, knn = load_artifacts()
labels = sorted(movies["label"].tolist())

with st.sidebar:
    st.markdown("### ⚙️ Settings")
    n = st.slider("How many films", 3, 10, 5)
    hit_weight = st.slider("Prefer box-office hits", 0.0, 0.5, 0.0, 0.05,
                           help="0 = pure similarity. Higher values push hits and blockbusters up the list.")
    same_genre = st.checkbox("Keep the main genre the same")
    years = (int(movies["releaseYear"].min()), int(movies["releaseYear"].max()))
    year_range = st.slider("Release years", years[0], years[1], years)
    st.markdown("---")
    api_key = st.text_input("TMDB API key (optional, for posters)", value=os.getenv("TMDB_API_KEY", ""), type="password")
    st.caption("Data: Bollywood Movie Dataset (Kaggle, mitesh58) - 1,284 Hindi films, 2001-2014.")

# ----------------------------------------------------------------------------- header
st.markdown(
    """
<div class="filmstrip"></div><div class="bulbs"></div>
<div class="hero">
  <div class="clap">🎬</div>
  <h1 class="title">Filmi Sifarish</h1>
  <p class="sub">फ़िल्मी सिफ़ारिश — pick a Bollywood film you like and discover films that feel the same.</p>
</div>
""",
    unsafe_allow_html=True,
)

if "choice" not in st.session_state:
    st.session_state["choice"] = "Dil Chahta Hai (2001)" if "Dil Chahta Hai (2001)" in labels else labels[0]


def surprise():
    st.session_state["choice"] = random.choice(labels)


c1, c2 = st.columns([4, 1])
with c1:
    choice = st.selectbox("Choose a movie", labels, key="choice")
with c2:
    st.write("")
    st.write("")
    st.button("🎲 Surprise me", on_click=surprise, use_container_width=True)

# ----------------------------------------------------------------------------- results
idx = int(movies.index[movies["label"] == choice][0])
row = movies.iloc[idx]
director = esc(row["directors"]) if isinstance(row["directors"], str) else "n/a"
cast = esc(row["actors"]) if isinstance(row["actors"], str) else "n/a"
st.markdown(
    f'<div class="pick"><div class="lbl">Now showing</div><h3>{esc(str(row["title"]))} ({row["releaseYear"]})</h3>'
    f'<div>{chips(row["genre"])}</div><p>Director: {director}</p><p>Cast: {cast}</p><p>{badge(row)}</p></div>',
    unsafe_allow_html=True,
)

recs = recommend(movies, matrix, knn, idx, n, hit_weight, same_genre, year_range)
if recs.empty:
    st.warning("No films match these filters. Widen the release years or untick 'Keep the main genre the same'.")
else:
    st.markdown('<h2 class="sec">🍿 You may also like</h2>', unsafe_allow_html=True)
    per_row = 5
    rank = 0
    for i in range(0, len(recs), per_row):
        cols = st.columns(per_row)
        for col, (_, r) in zip(cols, recs.iloc[i:i + per_row].iterrows()):
            rank += 1
            poster = fetch_poster(r["title"], r["releaseYear"], api_key)
            img = (f'<img class="poster" src="{esc(poster)}" alt="Poster of {esc(str(r["title"]))}">' if poster
                   else f'<div class="noposter">{esc(str(r["title"]))}</div>')
            actors = esc(", ".join(str(r["actors"]).split(" | ")[:3])) if isinstance(r["actors"], str) else ""
            col.markdown(
                f'<div class="card"><span class="rank">#{rank}</span>{img}<div class="meta">'
                f'<div class="t">{esc(str(r["title"]))} ({r["releaseYear"]})</div>'
                f'<div>{chips(r["genre"])}</div><div class="g">{actors}</div>'
                f'<div class="m">{badge(r)}</div>'
                f'<div class="bar" title="Similarity"><span style="width:{max(2, min(100, r["similarity"] * 100)):.0f}%"></span></div>'
                f'<div class="g">{r["similarity"] * 100:.0f}% similar</div></div></div>',
                unsafe_allow_html=True,
            )

st.markdown('<div class="bulbs"></div><div class="filmstrip"></div>'
            '<div class="footer">Filmi Sifarish · content-based recommender (TF-IDF + k-NN)</div>',
            unsafe_allow_html=True)
