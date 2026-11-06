import streamlit as st 

st.title("Liga Portugal Overview")
st.markdown(
    """
    Ferramenta de análise da **Liga Portugal 2025/26**, construída com dados de
    eventos da StatsBomb (passes, remates, duelos, ações defensivas, OBV...).
 
    - **Equipas** — escolhe uma equipa abaixo para ver o plantel completo
    - **Rankings** — melhores jogadores por golos, assistências, interceções...
    - **Perfil de Jogador** — métricas, radar de percentis e mapa de calor
    - **Comparação** — jogadores lado a lado
    """
)