import streamlit as st
import pickle
import pandas as pd
import requests
import time
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry  # ✅ Correct import

def set_background(image_url: str):
    st.markdown(
        f"""
        <style>
        .stApp {{
            background: url("{image_url}") no-repeat center center fixed;
            background-size: cover;
        }}
        </style>
        """,
        unsafe_allow_html=True
    )


# -------------------- Setup requests session with retries --------------------
session = requests.Session()
retry_strategy = Retry(
    total=5,  # Retry up to 5 times
    status_forcelist=[429, 500, 502, 503, 504],  # Retry on these HTTP codes
    backoff_factor=1  # 1s, 2s, 4s... wait between retries
)
adapter = HTTPAdapter(max_retries=retry_strategy)
session.mount("https://", adapter)
session.mount("http://", adapter)

# -------------------- API Settings --------------------
API_KEY = "13112123cea5581efb66a7c84887c955"  # Replace with your TMDb API key
BASE_URL = "https://api.themoviedb.org/3/movie/{}?api_key={}&language=en-US"

# -------------------- Fetch poster --------------------
def fetch_poster(movie_id):
    try:
        url = BASE_URL.format(movie_id, API_KEY)
        response = session.get(url, timeout=10)  # 10-second timeout
        response.raise_for_status()
        data = response.json()
        poster_path = data.get('poster_path')
        if poster_path:
            return "https://image.tmdb.org/t/p/w500" + poster_path
        else:
            return None
    except requests.exceptions.RequestException as e:
        print(f"Error fetching poster for movie ID {movie_id}: {e}")
        return None

# -------------------- Fetch streaming link --------------------
def fetch_watch_link(movie_id, region="US"):
    try:
        url = f"https://api.themoviedb.org/3/movie/{movie_id}/watch/providers?api_key={API_KEY}"
        response = session.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        providers = data.get("results", {}).get(region, {})
        if "link" in providers:
            return providers["link"]  # Official TMDb watch link
        return None
    except Exception as e:
        print(f"Error fetching providers for {movie_id}: {e}")
        return None

# -------------------- Make image clickable --------------------
def clickable_image(poster_url, movie_name, link_url):
    if poster_url and link_url:
        st.markdown(
            f"""
            <a href="{link_url}" target="_blank">
                <img src="{poster_url}" alt="{movie_name}" width="150"/>
            </a>
            """,
            unsafe_allow_html=True
        )
    elif poster_url:
        st.image(poster_url, caption=movie_name, width=150)
    else:
        st.text(movie_name)
        st.text("Poster not available")

# -------------------- Recommend function --------------------
def recommend(movie):
    try:
        movie_index = movies[movies['title'] == movie].index[0]
        distances = similarity[movie_index]
        movies_list = sorted(list(enumerate(distances)), reverse=True, key=lambda x: x[1])[1:6]

        recommended_movies = []
        recommended_posters = []
        recommended_links = []

        for i in movies_list:
            movie_id = movies.iloc[i[0]].movie_id
            title = movies.iloc[i[0]].title
            poster = fetch_poster(movie_id)
            link = fetch_watch_link(movie_id)

            recommended_movies.append(title)
            recommended_posters.append(poster)
            recommended_links.append(link)
            time.sleep(0.25)  # small delay to avoid rate limits

        return recommended_movies, recommended_posters, recommended_links
    except Exception as e:
        print(f"Error in recommend(): {e}")
        return [], [], []

# -------------------- Load data --------------------
movies_dict = pickle.load(open('movie_dict.pkl', 'rb'))
movies = pd.DataFrame(movies_dict)
similarity = pickle.load(open('similarity.pkl', 'rb'))

# -------------------- Streamlit UI --------------------
st.title('🎥 Movie Recommender System')
# Set custom background image
set_background("https://wallpapercave.com/wp/wp2712177.jpg")  # <-- replace with your favorite image link


selected_movie_name = st.selectbox(
    'Select a movie',
    movies['title'].values
)

if st.button('Recommend'):
    names, posters, links = recommend(selected_movie_name)

    if names and posters:
        cols = st.columns(5)
        for idx, col in enumerate(cols):
            if idx < len(names):
                with col:
                    clickable_image(posters[idx], names[idx], links[idx])
    else:
        st.error("Could not fetch recommendations at this time. Try again later.")
