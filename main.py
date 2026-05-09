import streamlit as st
import numpy as np
import matplotlib.pyplot as plt
import pandas as pd
from model import get_model_1, get_model_2
from solver import solve_model
from analysis import generate_interpretation, generate_recommendations

# --- CONFIGURATION DE LA PAGE ---
st.set_page_config(
    page_title="Optimisation CHU",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Style CSS pour un look très propre et épuré
st.markdown("""
    <style>
    .main-title { font-size: 2.2rem; color: #0F172A; font-weight: 800; padding-bottom: 0; margin-bottom: 5px; }
    .subtitle { font-size: 1.1rem; color: #64748B; margin-bottom: 20px; }
    .kpi-box { background-color: #F8FAFC; padding: 20px; border-radius: 12px; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.05); text-align: center; border-top: 4px solid #3B82F6; }
    .kpi-title { font-size: 1rem; color: #64748B; font-weight: 600; text-transform: uppercase; letter-spacing: 0.5px; }
    .kpi-value { font-size: 2.5rem; color: #0F172A; font-weight: bold; margin: 10px 0; }
    .reco-box { padding: 15px; border-radius: 8px; margin-bottom: 10px; font-size: 1.05rem; }
    .reco-red { background-color: #FEF2F2; border-left: 5px solid #EF4444; color: #7F1D1D; }
    .reco-orange { background-color: #FFF7ED; border-left: 5px solid #F97316; color: #9A3412; }
    .reco-green { background-color: #F0FDF4; border-left: 5px solid #10B981; color: #14532D; }
    </style>
""", unsafe_allow_html=True)

st.markdown('<div class="main-title">🏥 Assistant de Gestion des Flux Hospitaliers</div>', unsafe_allow_html=True)
st.markdown('<div class="subtitle">Prenez les bonnes décisions d\'investissement grâce à l\'intelligence artificielle et la programmation linéaire.</div>', unsafe_allow_html=True)

# --- SIDEBAR : CONTRÔLES SIMPLES ---
with st.sidebar:
    st.image("https://cdn-icons-png.flaticon.com/512/2966/2966327.png", width=60)
    st.header("🎛️ Panneau de Contrôle")
    st.markdown("Ajustez les ressources pour voir l'impact immédiat.")
    
    modele_choisi = st.selectbox("🎯 Quel est votre but principal ?", 
                                 ["Maximiser le nombre de patients (Recommandé)", 
                                  "Minimiser l'attente globale"])
    
    st.divider()
    
    st.subheader("👨‍⚕️ Équipes Médicales")
    cap_urgences = st.slider("Médecins Urgences", 5, 30, 12)
    cap_chirurgie = st.slider("Blocs de Chirurgie", 2, 20, 8)
    cap_pediatrie = st.slider("Pédiatres", 2, 20, 8)

    st.subheader("🏥 Logistique")
    cap_lits = st.slider("Lits Disponibles", 20, 100, 50)
    cap_infirmiers = st.slider("Effectif Infirmier (heures)", 50, 200, 120)

    demande_min = 15
    if "Minimiser" in modele_choisi:
        st.subheader("⚠️ Objectif Minimum")
        demande_min = st.slider("Patients minimum / jour", 5, 30, 15)

# --- CALCUL DU MODÈLE ---
is_mod1 = "Maximiser" in modele_choisi

if is_mod1:
    cost_vector, A_ub, b_ub, c_names = get_model_1(cap_urgences, cap_chirurgie, cap_pediatrie, cap_lits, cap_infirmiers)
else:
    cost_vector, A_ub, b_ub, c_names = get_model_2(cap_urgences, cap_chirurgie, cap_pediatrie, cap_lits, cap_infirmiers, demande_min)

result = solve_model(cost_vector, A_ub, b_ub, c_names, is_maximization=is_mod1)

# --- INTERFACE PRINCIPALE ---
if result["success"]:
    
    # 1. SECTION KPI (Toujours visible en haut)
    st.markdown("### 🏆 Résultat Optimal")
    col1, col2, col3, col4 = st.columns(4)
    
    label_obj = "SCORE GLOBAL" if is_mod1 else "ATTENTE TOTALE"
    
    with col1:
        st.markdown(f'<div class="kpi-box"><div class="kpi-title">{label_obj}</div><div class="kpi-value">{result["objective"]}</div></div>', unsafe_allow_html=True)
    with col2:
        st.markdown(f'<div class="kpi-box"><div class="kpi-title">URGENCES</div><div class="kpi-value">{result["x1"]} <span style="font-size:1rem">pat.</span></div></div>', unsafe_allow_html=True)
    with col3:
        st.markdown(f'<div class="kpi-box"><div class="kpi-title">CHIRURGIE</div><div class="kpi-value">{result["x2"]} <span style="font-size:1rem">pat.</span></div></div>', unsafe_allow_html=True)
    with col4:
        st.markdown(f'<div class="kpi-box"><div class="kpi-title">PÉDIATRIE</div><div class="kpi-value">{result["x3"]} <span style="font-size:1rem">pat.</span></div></div>', unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # 2. ONGLETS CLAIRS ET SIMPLES
    tab_reco, tab_simul, tab_comp, tab_math = st.tabs([
        "💡 Conseils & Diagnostics", 
        "🎮 Simulateur & Graphiques", 
        "⚖️ Comparaison des Stratégies",
        "⚙️ Sous le capot (Maths)"
    ])

    # ONGLET 1 : DIAGNOSTIC
    with tab_reco:
        # Nouvelle section d'explication du flux de patients
        total_patients = int(result["x1"] + result["x2"] + result["x3"])
        st.markdown("### 👥 Bilan du Flux de Patients")
        st.success(f"**Capacité d'accueil :** Avec la configuration actuelle, l'hôpital va prendre en charge de façon optimale **un total de {total_patients} patients par jour**.")
        
        c1, c2, c3 = st.columns(3)
        c1.info(f"🚑 **{int(result['x1'])} patients** aux Urgences")
        c2.warning(f"🔪 **{int(result['x2'])} patients** en Chirurgie")
        c3.info(f"🧸 **{int(result['x3'])} patients** en Pédiatrie")
        
        st.markdown("<hr style='margin: 1.5rem 0;'>", unsafe_allow_html=True)
        
        col_diag1, col_diag2 = st.columns([1.5, 1])
        
        with col_diag1:
            st.markdown("### 🎯 Conseils d'Investissement")
            recos = generate_recommendations(result)
            for r in recos:
                css_class = "reco-red" if r['emoji'] == "🔴" else ("reco-orange" if r['emoji'] == "🟠" else ("reco-green" if r['emoji'] == "🟢" else "reco-box"))
                st.markdown(f'<div class="reco-box {css_class}"><b>{r["emoji"]} {r["name"]} :</b> {r["gain"]}</div>', unsafe_allow_html=True)
                
            st.info("💡 **Explication simple :** Le système mathématique analyse les 'goulets d'étranglement'. S'il vous dit d'investir dans les Urgences en priorité (🔴), c'est parce que cette équipe bloque l'hôpital et empêche d'accueillir d'autres patients.")
            
        with col_diag2:
            st.markdown("### 🔍 État des Ressources")
            data = []
            for cnstr in result["active_constraints"]:
                data.append({"Ressource": cnstr['name'], "État": "🚨 Saturé", "Utilisé": f"{cnstr['usage']}/{cnstr['limit']}"})
            for cnstr in result["inactive_constraints"]:
                data.append({"Ressource": cnstr['name'], "État": "✅ Libre", "Utilisé": f"{cnstr['usage']}/{cnstr['limit']}"})
            
            st.dataframe(pd.DataFrame(data), use_container_width=True, hide_index=True)

    # ONGLET 2 : SIMULATEUR
    with tab_simul:
        st.markdown("### 🚀 Simulation Rapide d'Investissement")
        st.write("Testez l'embauche instantanée de +1 unité de personnel sans modifier vos paramètres :")
        
        col_btn1, col_btn2, col_btn3 = st.columns(3)
        
        def simuler_plus_un(ressource_index, nom_ressource):
            b_ub_sim = b_ub.copy()
            b_ub_sim[ressource_index] += 1
            res_sim = solve_model(cost_vector, A_ub, b_ub_sim, c_names, is_maximization=is_mod1)
            diff = round(res_sim['objective'] - result['objective'], 2)
            if diff > 0:
                st.success(f"**Bonne idée !** Embaucher un {nom_ressource} augmenterait le score de **+{diff}**.")
            else:
                st.warning(f"**Inutile pour le moment.** Embaucher un {nom_ressource} ne changera rien car l'hôpital est bloqué par autre chose.")
                
        with col_btn1:
            if st.button("🩺 Simuler : +1 Médecin Urgences"):
                simuler_plus_un(0, "Médecin aux Urgences")
        with col_btn2:
            if st.button("🔪 Simuler : +1 Bloc Chirurgical"):
                simuler_plus_un(1, "Bloc Chirurgical")
        with col_btn3:
            if st.button("👶 Simuler : +1 Pédiatre"):
                simuler_plus_un(2, "Pédiatre")
                
        st.markdown("---")
        st.markdown("### 📈 Visualisation de la Capacité (x3=0)")
        
        # Graphique plus épuré
        fig, ax = plt.subplots(figsize=(8, 4))
        x1_vals = np.linspace(0, 20, 200)
        
        ax.axhline(y=cap_chirurgie, color='#E11D48', label=f'Limite Chirurgie', linestyle='--', linewidth=1.5)
        ax.axvline(x=cap_urgences, color='#2563EB', label=f'Limite Urgences', linestyle='--', linewidth=1.5)
        
        x2_c4 = (cap_lits - 0.3 * x1_vals) / 2.0
        ax.plot(x1_vals, x2_c4, color='#D97706', label='Limite Lits', linewidth=1.5)
        
        x2_c5 = (cap_infirmiers - x1_vals) / 3.0
        ax.plot(x1_vals, x2_c5, color='#7C3AED', label='Limite Infirmières', linewidth=1.5)

        y_min = np.zeros_like(x1_vals)
        y_max = np.minimum.reduce([np.full_like(x1_vals, cap_chirurgie), x2_c4, x2_c5])
        
        if not is_mod1:
            x2_c6 = demande_min - x1_vals
            ax.plot(x1_vals, x2_c6, color='#059669', label='Demande Minimum', linewidth=1.5)
            y_min = np.maximum(y_min, demande_min - x1_vals)
        
        valid_idx = x1_vals <= cap_urgences
        ax.fill_between(x1_vals[valid_idx], y_min[valid_idx], y_max[valid_idx], where=(y_max[valid_idx] >= y_min[valid_idx]), color='#E2E8F0', alpha=0.5, label='Solutions Possibles')

        ax.plot(result["x1"], result["x2"], marker='o', color='#0F172A', markersize=10, label='Solution Idéale')
        
        ax.set_xlim(0, 20)
        ax.set_ylim(0, 15)
        ax.set_xlabel('Patients Urgences')
        ax.set_ylabel('Patients Chirurgie')
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.legend(loc='upper right', frameon=False)
        
        st.pyplot(fig)

    # ONGLET 3 : COMPARAISON
    with tab_comp:
        st.markdown("### ⚖️ Faut-il Maximiser ou Minimiser ?")
        st.write("Comparaison instantanée avec vos réglages actuels :")
        
        c1, A_ub1, b_ub1, cn1 = get_model_1(cap_urgences, cap_chirurgie, cap_pediatrie, cap_lits, cap_infirmiers)
        res1 = solve_model(c1, A_ub1, b_ub1, cn1, is_maximization=True)
        
        c2, A_ub2, b_ub2, cn2 = get_model_2(cap_urgences, cap_chirurgie, cap_pediatrie, cap_lits, cap_infirmiers, demande_min)
        res2 = solve_model(c2, A_ub2, b_ub2, cn2, is_maximization=False)
        
        col_c1, col_c2 = st.columns(2)
        with col_c1:
            st.info("#### Option A : Priorité au Volume\nTraiter le maximum de personnes.")
            st.metric("Score Z", res1['objective'])
            st.write(f"🏥 Urgences : {res1['x1']} | 🔪 Chirurgie : {res1['x2']} | 👶 Pédiatrie : {res1['x3']}")
            
        with col_c2:
            st.warning("#### Option B : Priorité à l'Attente\nTraiter juste le minimum pour ne pas saturer.")
            if res2['success']:
                st.metric("Attente Globale W", res2['objective'])
                st.write(f"🏥 Urgences : {res2['x1']} | 🔪 Chirurgie : {res2['x2']} | 👶 Pédiatrie : {res2['x3']}")
            else:
                st.error("Impossible avec les contraintes actuelles.")

    # ONGLET 4 : MATHS (POUR LE PROF)
    with tab_math:
        st.markdown("### 📐 Équations Mathématiques")
        st.write("Pour les curieux ou le jury, voici les équations exactes résolues en arrière-plan :")
        col_m1, col_m2 = st.columns(2)
        with col_m1:
            st.write("**Objectif :**")
            if is_mod1:
                st.latex(r"\max Z = 3x_1 + 2x_2 + x_3")
            else:
                st.latex(r"\min W = 2x_1 + 4x_2 + 3x_3")
        with col_m2:
            st.write("**Contraintes :**")
            st.latex(fr"x_1 \leq {cap_urgences} \quad x_2 \leq {cap_chirurgie} \quad x_3 \leq {cap_pediatrie}")
            st.latex(fr"0.3x_1 + 2x_2 + x_3 \leq {cap_lits}")
            st.latex(fr"x_1 + 3x_2 + 2x_3 \leq {cap_infirmiers}")
            if not is_mod1:
                st.latex(fr"x_1 + x_2 + x_3 \geq {demande_min}")

else:
    st.error("🚨 Problème critique : Les contraintes que vous avez choisies sont impossibles à respecter ensemble (ex: vous demandez de traiter plus de patients qu'il n'y a de médecins).")
