import streamlit as st
import os

st.set_page_config(
    page_title="CHU Nexus",
    page_icon="🏥",
    layout="wide"
)

# ── DESIGN SPLIT-SCREEN MODERNE ──────────────────────────────────────────────
st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;800&display=swap');
    
    html, body, [data-testid="stAppViewContainer"] {
        font-family: 'Plus Jakarta Sans', sans-serif;
        background-color: #FFFFFF;
    }
    
    .split-container {
        display: flex;
        height: 100vh;
        width: 100%;
    }
    
    .content-area {
        padding: 60px;
        display: flex;
        flex-direction: column;
        justify-content: center;
    }
    
    .nexus-title {
        font-size: 4.5rem;
        font-weight: 800;
        line-height: 1;
        color: #0F172A;
        margin-bottom: 20px;
        letter-spacing: -3px;
    }
    
    .nexus-desc {
        font-size: 1.2rem;
        color: #64748B;
        margin-bottom: 40px;
        max-width: 500px;
    }
    
    .stButton > button {
        background: #0F172A !important;
        color: white !important;
        border-radius: 12px !important;
        padding: 25px !important;
        font-weight: 700 !important;
        font-size: 1.1rem !important;
        border: none !important;
        transition: all 0.2s !important;
        text-align: left !important;
        width: 100% !important;
    }
    
    .stButton > button:hover {
        background: #3B82F6 !important;
        transform: translateX(10px) !important;
    }
    </style>
""", unsafe_allow_html=True)

# ── LAYOUT ───────────────────────────────────────────────────────────────────
col_img, col_txt = st.columns([1.2, 1])

with col_img:
    img_path = "assets/chu_nexus_hero_v3_png_1778276652408.png"
    if os.path.exists(img_path):
        st.image(img_path, use_container_width=True)
    else:
        st.warning("Image non trouvée. Veuillez vérifier le dossier assets.")

with col_txt:
    st.markdown('<div class="content-area">', unsafe_allow_html=True)
    st.markdown('<div style="color:#3B82F6; font-weight:800; letter-spacing:2px; margin-bottom:20px;">🏥 CHU NEXUS SYSTEM</div>', unsafe_allow_html=True)
    st.markdown('<h1 class="nexus-title">Optimisation <br>Hospitalière.</h1>', unsafe_allow_html=True)
    st.markdown('<p class="nexus-desc">La plateforme de pilotage qui place les médecins, les infirmiers et les patients au centre de chaque décision mathématique.</p>', unsafe_allow_html=True)
    
    if st.button("📊 OPTIMISEUR DE FLUX STRATÉGIQUE →", key="btn_o"):
        st.switch_page("pages/optimiseur.py")
        
    st.write("")
    
    if st.button("🤖 JUMEAU NUMÉRIQUE & SIMULATION →", key="btn_s"):
        st.switch_page("pages/simulateur_live.py")
    
    st.markdown('<div style="margin-top: 80px; color: #CBD5E1; font-size: 0.8rem;">Innovation & Excellence • v3.3 stable</div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)
