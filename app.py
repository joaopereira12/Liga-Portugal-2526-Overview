# app.py
import streamlit as st

#render_sidebar()

pg = st.navigation([
        st.Page("views/home.py", title="Home", icon=":material/home:", default=True),
        #st.Page("views/players.py", title="Players", icon=":material/leaderboard:"),
        st.Page("views/player_detail.py", title="Player Profile", icon=":material/person:"),
        st.Page("views/compare.py", title="Compare Players", icon=":material/compare_arrows:")
])

st.set_page_config(page_title="Liga Portugal 25/26", layout="wide")

pg.run()