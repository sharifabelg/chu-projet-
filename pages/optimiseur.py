import streamlit as st
import numpy as np
import matplotlib.pyplot as plt
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import random
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from model import get_model_1, get_model_2, get_dynamic_model
from solver import solve_model
from analysis import generate_recommendations, generate_excel_solver
from simplex import simplex_tableaux, compute_dual

st.set_page_config(
    page_title="CHU - Optimiseur de Flux",
    page_icon="🏥",
    layout="wide"
)

# ── DESIGN DYNAMIQUE (CHU RÉEL) ───────────────────────────────────────────────
st.markdown("""
    <style>
    @import url('https://cdnjs.cloudflare.com/ajax/libs/animate.css/4.1.1/animate.min.css');
    
    .live-dot {
        height: 10px; width: 10px; background-color: #10B981;
        border-radius: 50%; display: inline-block;
        animation: pulse-green 1.5s infinite;
        margin-right: 5px;
    }
    @keyframes pulse-green {
        0% { transform: scale(0.95); box-shadow: 0 0 0 0 rgba(16, 185, 129, 0.7); }
        70% { transform: scale(1); box-shadow: 0 0 0 10px rgba(16, 185, 129, 0); }
        100% { transform: scale(0.95); box-shadow: 0 0 0 0 rgba(16, 185, 129, 0); }
    }
    .chu-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 16px;
        padding: 24px;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
        border-top: 4px solid #3B82F6;
        transition: all 0.2s ease-in-out;
        color: #1E293B;
    }
    .chu-card:hover { transform: translateY(-4px); box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1); }
    .chu-card-red { border-top-color: #EF4444; }
    .chu-card-green { border-top-color: #10B981; }
    
    .progress-bg { background: #F1F5F9; border-radius: 20px; height: 10px; margin-top: 15px; overflow: hidden; }
    .progress-fill { height: 100%; border-radius: 20px; transition: width 1s ease; }

    .ticker-container {
        background: #F8FAFC;
        color: #475569; padding: 12px 0;
        border-radius: 12px; margin-bottom: 30px;
        border: 1px solid #E2E8F0;
        overflow: hidden; white-space: nowrap;
    }
    .ticker-text {
        display: inline-block; padding-left: 100%;
        animation: ticker 30s linear infinite; font-weight: 500;
    }
    @keyframes ticker { 0% { transform: translate3d(0, 0, 0); } 100% { transform: translate3d(-100%, 0, 0); } }

    /* Tabs Modern Styling */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px; background: #F1F5F9; padding: 6px; border-radius: 12px;
    }
    .stTabs [data-baseweb="tab"] {
        background-color: transparent; border-radius: 8px; padding: 10px 20px; color: #64748B; border: none;
    }
    .stTabs [aria-selected="true"] {
        background-color: white !important; color: #3B82F6 !important;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1) !important;
    }

    /* Recommendation Cards */
    .reco-card {
        padding: 20px; border-radius: 16px; margin-bottom: 15px;
        border-left: 6px solid; background: white;
        box-shadow: 0 1px 3px rgba(0,0,0,0.1);
    }
    </style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="ticker-container">
    <div class="ticker-text">
        🚨 ALERTE : Arrivée imminente SMUR (Patient critique) • ✅ BLOC 2 : Opération terminée avec succès • 👨‍⚕️ EFFECTIFS : Relève de garde en cours • 🛏️ HOSPITALISATION : 3 lits disponibles
    </div>
</div>
""", unsafe_allow_html=True)

# ── INITIALISATION SESSION_STATE (POUR LE SIMULATEUR) ─────────────────────────
if 'cap_urg' not in st.session_state: st.session_state.cap_urg = 12
if 'cap_chi' not in st.session_state: st.session_state.cap_chi = 8
if 'cap_ped' not in st.session_state: st.session_state.cap_ped = 8

# ── HEADER ────────────────────────────────────────────────────────────────────
col_back, col_title = st.columns([1, 8])
with col_back:
    if st.button("← Accueil"):
        st.switch_page("accueil.py")
with col_title:
    st.title("🏥 Centre de Pilotage Hospitalier (CHU)")
    st.write("Ajustez les ressources et gérez les flux de patients en temps réel.")

# --- INITIALISATION DYNAMIQUE DES SERVICES ---
if "services" not in st.session_state:
    st.session_state.services = [
        {"name": "Urgences", "weight": 3, "bed_cons": 0.2, "color": "#0EA5E9"},
        {"name": "Chirurgie", "weight": 2, "bed_cons": 1.5, "color": "#BE123C"},
        {"name": "Pédiatrie", "weight": 1, "bed_cons": 1.0, "color": "#0D9488"}
    ]

# -- CALLBACKS POUR LE SIMULATEUR --
def add_urg(): st.session_state.cap_urg = min(30, st.session_state.cap_urg + 1)
def add_chi(): st.session_state.cap_chi = min(20, st.session_state.cap_chi + 1)
def add_ped(): st.session_state.cap_ped = min(20, st.session_state.cap_ped + 1)
def reset_sim():
    st.session_state.cap_urg = 12
    st.session_state.cap_chi = 8
    st.session_state.cap_ped = 8

# ── SIDEBAR (PARAMÈTRES) ──────────────────────────────────────────────────────
with st.sidebar:
    st.header("🎛️ Paramètres de Simulation")
    modele_choisi = st.radio(
        "Objectif stratégique",
        ["Maximisation (Patients)", "Minimisation (Attente)"]
    )
    
    st.divider()
    st.header("⚙️ Configuration des Services")
    with st.expander("➕ Ajouter un Service"):
        new_name = st.text_input("Nom du Service", placeholder="Ex: Maternité")
        new_weight = st.slider("Importance (Poids)", 1, 10, 5)
        new_cons = st.slider("Consommation Lits/Patient", 0.1, 5.0, 1.0)
        new_color = st.color_picker("Couleur du Service", "#6366F1")
        if st.button("Confirmer l'Ajout"):
            if new_name:
                st.session_state.services.append({
                    "name": new_name, "weight": new_weight, 
                    "bed_cons": new_cons, "color": new_color
                })
                st.rerun()

    if len(st.session_state.services) > 3:
        if st.button("🗑️ Réinitialiser les Services"):
            del st.session_state.services
            st.rerun()

    st.divider()
    st.subheader("⚖️ Poids des Variables")
    for s in st.session_state.services:
        s["weight"] = st.slider(f"Poids {s['name']}", 1, 10, s["weight"])

    st.divider()
    st.subheader("👨‍⚕️ Effectifs & Logistique")
    cap_urgences  = st.slider("Médecins Urgences", 5, 30, key='cap_urg')
    cap_chirurgie = st.slider("Blocs de Chirurgie", 2, 20, key='cap_chi')
    cap_pediatrie = st.slider("Pédiatres", 2, 20, key='cap_ped')
    cap_lits       = st.slider("Lits Disponibles", 20, 100, key='cap_lits')
    cap_infirmiers = st.slider("Effectif Infirmier (h/j)", 50, 200, key='cap_inf')

    if "Minimisation" in modele_choisi:
        demande_min = st.slider("Demande min. (pats/j)", 5, 30, 15)
    else:
        demande_min = 15

    if st.button("Réinitialiser les Capacités", on_click=reset_sim):
        pass

# Global logic update
is_mod1 = "Maximisation" in modele_choisi

# --- RÉSOLUTION DYNAMIQUE ---
original_weights = [s["weight"] for s in st.session_state.services]
global_caps = {
    "cap_urgences": cap_urgences,
    "cap_chirurgie": cap_chirurgie,
    "cap_pediatrie": cap_pediatrie, # Sans accent pour matcher le normalizer
    "cap_lits": cap_lits,
    "cap_staff": cap_infirmiers
}

# On utilise le modèle dynamique avec la demande minimale si besoin
cost_vector, A_ub, b_ub, c_names = get_dynamic_model(
    st.session_state.services, 
    global_caps, 
    is_maximization=is_mod1, 
    demande_min=demande_min if not is_mod1 else None
)

result = solve_model(cost_vector, A_ub, b_ub, c_names, is_maximization=is_mod1)

if result.get("success") and "x" in result:
    # Sauvegarde pour le simulateur (compatibilité 3 premiers)
    res_x = result['x']
    if len(res_x) >= 3:
        st.session_state.opt_x1 = res_x[0]
        st.session_state.opt_x2 = res_x[1]
        st.session_state.opt_x3 = res_x[2]
    # ── TABS (NAVIGATION) ─────────────────────────────────────────────────────────
    tab_dash, tab_graph, tab_simplex, tab_dual, tab_excel, tab_reco, tab_sim = st.tabs([
        "📊 Tableau de Bord", 
        "📈 Méthode Graphique",
        "📋 Algorithme Simplexe",
        "🔄 Analyse de Dualité",
        "📥 Solveur Excel",
        "💡 Recommandations", 
        "🤖 Simulation"
    ])
    
    with tab_dash:
        st.subheader("🛰️ Vue d'Ensemble & Optimisation")
        # KPI ROW
        # KPI ROW DYNAMIQUE
        cols = st.columns(len(st.session_state.services) + 1)
        for i, s in enumerate(st.session_state.services):
            with cols[i]:
                val = round(result['x'][i], 1)
                cap_ref = 20 # Par défaut
                if s["name"] == "Urgences": cap_ref = cap_urgences
                elif s["name"] == "Chirurgie": cap_ref = cap_chirurgie
                elif s["name"] == "Pédiatrie": cap_ref = cap_pediatrie
                
                pct = int(val/cap_ref*100) if cap_ref > 0 else 0
                st.markdown(f'''
                    <div class="chu-card" style="border-top-color: {s["color"]}">
                        <div style="display:flex; justify-content:space-between; align-items:center;">
                            <b><span class="live-dot" style="background:{s["color"]}"></span> {s["name"].upper()}</b>
                            <span style="font-size:0.7rem; color:{s["color"]};">ACTIF</span>
                        </div>
                        <div style="font-size:2.2rem; font-weight:800; color:{s["color"]}; margin: 10px 0;">
                            {val} <small style="font-size:1rem; color:grey;">flux</small>
                        </div>
                        <div class="progress-bg"><div class="progress-fill" style="width:{min(100, pct)}%; background:{s["color"]};"></div></div>
                        <div style="font-size:0.75rem; color:#64748B; margin-top:8px;">Occupation : {pct}%</div>
                    </div>
                ''', unsafe_allow_html=True)
        
        with cols[-1]:
            occ_lits = int(sum([result['x'][i] * s["bed_cons"] for i, s in enumerate(st.session_state.services)]))
            pct = min(100, int(occ_lits/cap_lits*100))
            st.markdown(f'<div class="chu-card" style="border-top-color: #F59E0B;"><b>🏨 TOTAL LITS</b><div style="font-size:2rem; font-weight:800; color:#F59E0B">{occ_lits} <small style="font-size:1rem; color:grey;">occupés</small></div><div class="progress-bg"><div class="progress-fill" style="width:{pct}%; background:#F59E0B;"></div></div><div style="font-size:0.8rem; color:grey; margin-top:5px;">Sur {cap_lits} lits disponibles</div></div>', unsafe_allow_html=True)
        
        st.divider()
        st.info("💡 Les détails de l'analyse géométrique sont maintenant disponibles dans l'onglet **'📈 Méthode Graphique'** pour une meilleure visibilité.")

    with tab_graph:
        st.subheader("📐 Analyse Géométrique & Zone Réalisable")
        st.markdown("""
        <div style="background:#F0F9FF; padding:20px; border-radius:16px; border:1px solid #BAE6FD; margin-bottom:20px;">
            <b>Explorez l'espace des solutions</b> : Sélectionnez deux services pour les axes, et ajustez le troisième pour voir comment les limites du CHU évoluent.
        </div>
        """, unsafe_allow_html=True)
        
        # Mapping dynamique des variables
        v_map = {f"{s['name']} (x{i+1})": i for i, s in enumerate(st.session_state.services)}
        service_names_list = list(v_map.keys())

        c_p1, c_p2, c_p3 = st.columns([1, 1, 1.5])
        with c_p1:
            var_x = st.selectbox("Axe X (Abscisses)", service_names_list, index=0)
        with c_p2:
            var_y = st.selectbox("Axe Y (Ordonnées)", service_names_list, index=min(1, len(service_names_list)-1))
        
        if var_x == var_y:
            st.warning("Veuillez choisir deux variables différentes pour les axes.")
        else:
            idx_x = v_map[var_x]
            idx_y = v_map[var_y]
            
            # Pour les autres variables (non X, non Y), on utilise leurs valeurs optimales
            # ou on permet d'en ajuster une si il y en a exactement 3
            autres_indices = [i for i in range(len(st.session_state.services)) if i not in [idx_x, idx_y]]
            
            # Dictionnaire des valeurs fixées pour les autres variables
            fixed_values = {i: result['x'][i] for i in autres_indices}
            
            with c_p3:
                if len(autres_indices) == 1:
                    idx_z = autres_indices[0]
                    name_z = st.session_state.services[idx_z]["name"]
                    cap_z = 20 # Valeur par défaut
                    # Recherche de la capacité spécifique
                    import unicodedata
                    def norm(t): return "".join(c for c in unicodedata.normalize('NFD', t) if unicodedata.category(c) != 'Mn').lower().replace(' ', '_')
                    cap_key = f"cap_{norm(name_z)}"
                    cap_z_val = global_caps.get(cap_key, 30)
                    
                    fixed_values[idx_z] = st.slider(f"Ajuster {name_z} (Fixé)", 0, int(cap_z_val*1.5)+1, int(result['x'][idx_z]))
                elif len(autres_indices) > 1:
                    st.info(f"💡 {len(autres_indices)} autres services sont fixés à leurs valeurs optimales pour la projection 2D.")

            # Reconstruction du problème 2D
            fig = go.Figure()
            
            # Limites des axes (Capacités individuelles si elles existent)
            import unicodedata
            def norm(t): return "".join(c for c in unicodedata.normalize('NFD', t) if unicodedata.category(c) != 'Mn').lower().replace(' ', '_')
            
            limit_x = global_caps.get(f"cap_{norm(st.session_state.services[idx_x]['name'])}", 30)
            limit_y = global_caps.get(f"cap_{norm(st.session_state.services[idx_y]['name'])}", 30)
            
            # Grille de calcul
            max_plot_x = max(limit_x * 1.5, result['x'][idx_x] * 1.5, 10)
            max_plot_y = max(limit_y * 1.5, result['x'][idx_y] * 1.5, 10)
            x_plot = np.linspace(0, max_plot_x, 400)
            
            # Calcul de la zone réalisable (Projections avec slider_z)
            y_max_vals = np.full_like(x_plot, max_plot_y)
            y_min_vals = np.zeros_like(x_plot)
            y_max_vals = np.minimum(y_max_vals, limit_y)
            
            for i, row in enumerate(A_ub):
                # On soustrait l'impact des variables fixées du second membre (b)
                # b_eff = b - Somme(coeff_k * x_k) pour k non X, non Y
                impact_autres = sum([row[k] * fixed_values[k] for k in autres_indices])
                rhs_eff = b_ub[i] - impact_autres
                
                coef_x, coef_y = row[idx_x], row[idx_y]
                
                if coef_y > 0:
                    y_c = (rhs_eff - coef_x * x_plot) / coef_y
                    y_max_vals = np.minimum(y_max_vals, y_c)
                elif coef_y < 0:
                    y_c = (rhs_eff - coef_x * x_plot) / coef_y
                    y_min_vals = np.maximum(y_min_vals, y_c)
            
            y_max_vals = np.maximum(y_min_vals, y_max_vals)
            
            # Masque final
            final_mask = (x_plot <= limit_x)
            for i, row in enumerate(A_ub):
                if row[idx_y] == 0 and row[idx_x] > 0:
                    impact_autres = sum([row[k] * fixed_values[k] for k in autres_indices])
                    rhs_eff = b_ub[i] - impact_autres
                    v_limit = rhs_eff / row[idx_x]
                    final_mask = final_mask & (x_plot <= v_limit)
            
            # 🎨 COULEURS VIBRANTES
            color_feasible = 'rgba(16, 185, 129, 0.2)' # Emerald Green
            color_lines = ["#6366F1", "#F59E0B", "#EC4899", "#06B6D4", "#8B5CF6"] # Indigo, Amber, Pink, Cyan, Violet
            
            if np.any(final_mask):
                fig.add_trace(go.Scatter(
                    x=np.concatenate([x_plot[final_mask], x_plot[final_mask][::-1]]),
                    y=np.concatenate([y_max_vals[final_mask], y_min_vals[final_mask][::-1]]),
                    fill='toself', fillcolor=color_feasible,
                    line=dict(color='rgba(16, 185, 129, 0.4)', width=2),
                    name='Zone Réalisable (Valid)'
                ))

            # Tracé des limites individuelles
            for i, row in enumerate(A_ub):
                coef_x, coef_y = row[idx_x], row[idx_y]
                impact_autres = sum([row[k] * fixed_values[k] for k in autres_indices])
                rhs_eff = b_ub[i] - impact_autres
                
                name = c_names[i] if i < len(c_names) else f"Limite {i+1}"
                
                if coef_y != 0:
                    y_line = (rhs_eff - coef_x * x_plot) / coef_y
                    mask_line = (y_line >= 0) & (y_line <= max_plot_y * 1.5)
                    fig.add_trace(go.Scatter(
                        x=x_plot[mask_line], y=y_line[mask_line],
                        mode='lines', line=dict(width=2, color=color_lines[i % len(color_lines)]),
                        name=f"Ressource : {name}"
                    ))
            
            # Point optimal ACTUEL (si on est sur la tranche optimale)
            is_optimal_slice = True
            if len(autres_indices) == 1:
                idx_z = autres_indices[0]
                is_optimal_slice = abs(fixed_values[idx_z] - result['x'][idx_z]) < 0.1
            
            if is_optimal_slice:
                fig.add_trace(go.Scatter(
                    x=[result['x'][idx_x]], y=[result['x'][idx_y]],
                    mode='markers+text',
                    marker=dict(color='#EF4444', size=18, symbol='star', line=dict(color='white', width=3)),
                    text=["SOLUTION OPTIMALE"], textposition="top center",
                    name='Optimum Global'
                ))
            
            # Objectif (Z)
            # Z = wx*x + wy*y + Somme(wk * xk_fixé)
            w_vals = [s["weight"] for s in st.session_state.services]
            wx, wy = w_vals[idx_x], w_vals[idx_y]
            impact_obj_autres = sum([w_vals[k] * fixed_values[k] for k in autres_indices])
            
            if wy != 0:
                y_obj = (result['objective'] - impact_obj_autres - wx*x_plot) / wy
                obj_mask = (y_obj >= 0) & (y_obj <= max_plot_y * 1.5)
                fig.add_trace(go.Scatter(x=x_plot[obj_mask], y=y_obj[obj_mask], 
                                       name='Niveau d\'Objectif', line=dict(color='#EF4444', width=2, dash='dot')))
            
            fig.update_layout(
                xaxis_title=f"{var_x} (Patients)",
                yaxis_title=f"{var_y} (Patients)",
                template="plotly_white", height=700,
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
            )
            st.plotly_chart(fig, use_container_width=True)
            
            if len(autres_indices) == 1:
                idx_z = autres_indices[0]
                name_z = st.session_state.services[idx_z]["name"]
                opt_z = result['x'][idx_z]
                is_optimal_slice = abs(fixed_values[idx_z] - opt_z) < 0.1
                if is_optimal_slice:
                    st.success(f"✅ Vous visualisez actuellement la tranche **optimale** ({name_z} = {fixed_values[idx_z]}).")
                else:
                    st.warning(f"⚠️ Vous visualisez une tranche **non-optimale** ({name_z} = {fixed_values[idx_z]}). L'optimum se trouve à {int(opt_z)}.")
            elif len(autres_indices) > 1:
                st.success("✅ La zone réalisable affichée correspond à la projection optimale de toutes les autres variables.")

    with tab_simplex:
        st.subheader("📋 Algorithme du Simplexe : Résolution Pas-à-Pas")
        st.markdown("""
        <div style="background:#F8FAFC; padding:20px; border-radius:16px; border-left:6px solid #6366F1; margin-bottom:20px;">
            L'algorithme du Simplexe explore les sommets de la zone réalisable pour trouver l'optimum. 
            Chaque tableau ci-dessous représente une étape de cette exploration.
        </div>
        """, unsafe_allow_html=True)
        
        sx = simplex_tableaux(original_weights, A_ub, b_ub, c_names, is_maximization=is_mod1)
        if sx["success"]:
            st.success(f"🎯 Convergence réussie en {sx['iterations']} itérations.")
            
            for i, tab_info in enumerate(sx["tableaux"]):
                with st.expander(f"📍 {tab_info['titre']}", expanded=(i == len(sx["tableaux"])-1)):
                    if i > 0:
                        st.info(f"🔄 **Action** : Le pivot a été identifié à la ligne **{tab_info['pivot_row']+1}** et colonne **{tab_info['pivot_col']+1}**.")
                        st.markdown(f"""
                        *   **Variable Entrante** : Celle qui possède le coefficient le plus négatif dans la ligne Z.
                        *   **Variable Sortante** : Celle qui limite le plus l'augmentation de la variable entrante (Ratio minimum).
                        """)
                    
                    st.dataframe(tab_info["df"], use_container_width=True, hide_index=True)
                    
                    if i == len(sx["tableaux"]) - 1:
                        st.success("✅ **Solution Optimale atteinte !** Tous les coefficients de la ligne Z sont positifs.")
                    else:
                        st.markdown("---")
        else:
            st.error("L'algorithme n'a pas pu converger.")

    with tab_dual:
        st.subheader("🔄 Confrontation Primal vs Dual")
        
        st.markdown("""
        <div style="background:#F0F9FF; padding:20px; border-radius:16px; border:1px solid #BAE6FD; margin-bottom:20px;">
            <b>Théorème de Dualité Forte</b> : À l'optimum, la valeur du flux (Primal) est strictement égale à la valeur des ressources (Dual). 
            Cela signifie que chaque unité de ressource est exploitée à son maximum de rentabilité.
        </div>
        """, unsafe_allow_html=True)
        
        dual = compute_dual(original_weights, A_ub, b_ub, c_names, is_maximization=is_mod1)
        
        # --- L'ÉQUILIBRE PRIMAL-DUAL ---
        c_p, c_d = st.columns(2)
        
        with c_p:
            st.markdown("### 🟦 PROBLÈME PRIMAL")
            st.info("Objectif : Maximisation de l'activité hospitalière")
            st.latex(f"\\max \\; Z = " + " + ".join([f"{original_weights[i]}x_{i+1}" for i in range(len(original_weights))]))
            st.markdown("**Contraintes de ressources :**")
            for i, name in enumerate(c_names):
                row_coeffs = A_ub[i]
                eq = " + ".join([f"{row_coeffs[j]}x_{j+1}" for j in range(len(row_coeffs))])
                st.latex(f"{eq} \\leq {b_ub[i]} \\quad \\text{{{name}}}")
            
            st.success(f"**Score Optimal Z = {result['objective']}**")

        with c_d:
            st.markdown("### 🟩 PROBLÈME DUAL")
            st.info("Objectif : Valorisation des ressources limitantes")
            st.latex(dual['obj_latex'])
            st.markdown("**Contraintes de rentabilité :**")
            for eq in dual['constraint_latexes']:
                st.latex(f"{eq}")
            
            dual_obj = round(dual['dual_result']['objective'], 2) if dual['dual_result']['success'] else "N/A"
            st.success(f"**Score Optimal W = {dual_obj}**")

        st.divider()
        st.subheader("📊 Interprétation des Shadow Prices (Variables Duales)")
        st.write("Les variables duales $y_i$ indiquent le gain espéré sur $Z$ pour une unité de ressource $i$ supplémentaire.")
        
        all_c = result["active_constraints"] + result["inactive_constraints"]
        cols_dual = st.columns(len(all_c))
        for i, c in enumerate(all_c):
            with cols_dual[i]:
                color = "#10B981" if c['prix_marginal'] > 0 else "#64748B"
                st.metric(label=f"Valeur {c['name']}", value=f"{c['prix_marginal']} pts", 
                          delta="Critique" if c['prix_marginal'] > 0 else "Surplus", delta_color="normal" if c['prix_marginal'] > 0 else "off")
                st.caption(f"Variable duale $y_{{{i+1}}}$")

    with tab_excel:
        st.subheader("📥 Solveur Microsoft Excel")
        st.markdown("""
        <div style="background:#F1F5F9; padding:20px; border-radius:16px; border:1px solid #E2E8F0; margin-bottom:20px;">
            <h4>🚀 Exportation Prête à l'Emploi</h4>
            <p>Ce module génère un fichier Excel pré-rempli avec vos coefficients et vos contraintes. 
            Les formules <b>SUMPRODUCT</b> sont déjà intégrées pour fonctionner directement avec le complément 'Solveur'.</p>
        </div>
        """, unsafe_allow_html=True)
        
        excel_data = generate_excel_solver(cost_vector, A_ub, b_ub, is_maximization=is_mod1)
        
        st.download_button(
            label="📥 Télécharger le Modèle pour Excel (.xlsx)",
            data=excel_data,
            file_name="CHU_Nexus_Solver.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
        
        with st.expander("💡 Comment utiliser ce fichier dans Excel ?", expanded=True):
            st.write("1. Ouvrez le fichier téléchargé.")
            st.write("2. Activez le complément **Solveur** (Fichier > Options > Compléments > Atteindre).")
            st.write("3. Allez dans l'onglet **Données** > **Solveur**.")
            st.write("4. Les paramètres sont déjà indiqués dans la feuille Excel (Objectif en E5, Variables B3:D3).")
            st.write("5. Cliquez sur **Résoudre**.")

    with tab_reco:
        st.subheader("💡 Recommandations Stratégiques")
        c_g1, c_g2 = st.columns(2)
        with c_g1:
            services_names = [s["name"] for s in st.session_state.services]
            df_pie = pd.DataFrame({"Service": services_names, "Nombre": result["x"]})
            fig_pie = px.pie(df_pie, values='Nombre', names='Service', color_discrete_sequence=[s["color"] for s in st.session_state.services], hole=0.4)
            st.plotly_chart(fig_pie, width='stretch')
        with c_g2:
            all_c = result["active_constraints"] + result["inactive_constraints"]
            fig_bar = go.Figure(go.Bar(x=[(c['usage']/c['limit'])*100 if c['limit'] > 0 else 0 for c in all_c], y=[c['name'] for c in all_c], orientation='h', marker=dict(colorscale='Blues')))
            st.plotly_chart(fig_bar, width='stretch')
        
        st.divider()
        recos = generate_recommendations(result)
        for r in recos:
            color = "#EF4444" if r['emoji'] == "🔴" else "#F59E0B" if r['emoji'] == "🟠" else "#10B981"
            st.markdown(f'<div class="reco-card" style="border-left-color: {color};"><span style="font-size:1.2rem; margin-right:10px;">{r["emoji"]}</span><b style="color:#1E293B;">{r["name"]}</b> : <span style="color:{color}; font-weight:bold;">{r["gain"]}</span></div>', unsafe_allow_html=True)

    with tab_sim:
        st.subheader("🤖 Simulation & Jumeau Numérique")
        st.info("Ajustez le staff en temps réel et observez l'impact sur l'optimisation.")
        c_s1, c_s2, c_s3, c_s4 = st.columns(4)
        c_s1.button("➕ 1 Médecin Urgences", width='stretch', on_click=add_urg)
        c_s2.button("➕ 1 Bloc Chirurgie", width='stretch', on_click=add_chi)
        c_s3.button("➕ 1 Pédiatre", width='stretch', on_click=add_ped)
        c_s4.button("🔄 Réinitialiser", width='stretch', on_click=reset_sim)
        st.metric("Score Global (Z/W)", result['objective'])
        st.divider()
        st.markdown("#### 🔗 Accès au Simulateur Temps-Réel")
        st.write("Pour une vision par agent (lit par lit), accédez au simulateur haute-fidélité.")
        if st.button("▶️ LANCER LE JUMEAU NUMÉRIQUE", type="primary"):
            st.switch_page("pages/simulateur_live.py")

else:
    st.error("Problème infaisable. Veuillez ajuster les contraintes.")
