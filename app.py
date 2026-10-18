# app.py
import streamlit as st

st.set_page_config(page_title="Liga Portugal 25/26", layout="wide")

pg = st.navigation([
        st.Page("pages/home.py", title="Home", icon="⚽"),
        st.Page("pages/dashboard_equipa.py", title="Dashboard Equipa", icon="⚽")
])

pg.run()