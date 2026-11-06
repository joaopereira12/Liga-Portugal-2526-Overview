# app.py
import streamlit as st

#render_sidebar()

pg = st.navigation([
        st.Page("views/home.py", title="Home", icon="🏠", default=True),
        st.Page("views/players.py", title="Players", icon="⚽"),
        st.Page("views/player_detail.py", title="Player Profile"),
        st.Page("views/compare.py", title="Compare Players")
])

st.set_page_config(page_title="Liga Portugal 25/26", layout="wide")

pg.run()