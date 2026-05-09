import streamlit as st
import time
import random
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

st.set_page_config(page_title="CHU NEXUS - Clinical HUD", page_icon="🏥", layout="wide")

# -- CLINICAL LIGHT HUD DESIGN --
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono&display=swap');

html, body, [data-testid="stAppViewContainer"] {
    background-color: #F1F5F9; /* Slate 100 - Pro Gray */
    color: #0F172A;
    font-family: 'Inter', sans-serif;
}

/* PROFESSIONAL HUD CARDS */
.kpi-box {
    background: #FFFFFF; padding: 15px; border-radius: 12px;
    text-align: center; border: 1px solid #E2E8F0;
    box-shadow: 0 2px 4px rgba(0,0,0,0.05);
}
    .status-badge {
        padding: 5px 15px; border-radius: 20px; font-weight: bold; font-size: 0.8rem;
        display: inline-block; margin-bottom: 10px;
    }
    .mission-clock {
        background: #1E293B; color: #F8FAFC; padding: 5px 15px; border-radius: 20px;
        font-family: 'Courier New', Courier, monospace; font-weight: bold; font-size: 0.9rem;
        display: inline-block; margin-left: 10px; border: 1px solid #334155;
    }
.status-normal { background: #DCFCE7; color: #166534; border: 1px solid #BBF7D0; }
.status-warning { background: #FEF3C7; color: #92400E; border: 1px solid #FDE68A; }
.status-critical { background: #FEE2E2; color: #991B1B; border: 1px solid #FECACA; }
.hud-card {
    background: #FFFFFF;
    border-radius: 12px;
    padding: 20px;
    margin-bottom: 20px;
    border: 1px solid #E2E8F0;
    box-shadow: 0 1px 3px rgba(0,0,0,0.05), 0 1px 2px rgba(0,0,0,0.03);
    transition: box-shadow 0.2s ease;
}
.hud-card:hover {
    box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
}

.hud-title { 
    font-size: 0.75rem; font-weight: 600; color: #64748B; letter-spacing: 1.5px; text-transform: uppercase;
    margin-bottom: 15px; display: flex; align-items: center; gap: 8px;
    border-bottom: 1px solid #F1F5F9; padding-bottom: 8px;
}
.hud-title::before { content: '●'; color: #0EA5E9; font-size: 0.6rem; }

/* KPI DASHBOARD */
.kpi-row { display: flex; gap: 15px; margin-bottom: 25px; }
.kpi-box { 
    flex: 1; background: #FFFFFF; border: 1px solid #E2E8F0;
    padding: 18px; border-radius: 10px; text-align: left;
    box-shadow: 0 1px 2px rgba(0,0,0,0.05);
}
.kpi-val { font-size: 1.8rem; font-weight: 700; display: block; font-family: 'JetBrains Mono'; color: #0284C7; }
.kpi-lab { font-size: 0.6rem; text-transform: uppercase; letter-spacing: 1px; color: #64748B; font-weight: 500; }

/* AGENT STATUS GRID */
.ent-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(65px, 1fr)); gap: 10px; }

.ent-card { 
    height: 65px; border-radius: 8px; display: flex; flex-direction: column; align-items: center; justify-content: center; 
    font-size: 0.75rem; font-weight: 500; background: #F8FAFC; border: 1px solid #F1F5F9;
    transition: all 0.2s ease;
}

/* Statuses - Professional Colors */
.s-libre { color: #94A3B8; border-style: solid; background: #F8FAFC; border-color: #E2E8F0; }
.s-occupe { background: #F0F9FF; color: #0369A1; border-color: #BAE6FD; }
.s-chirurgie { 
    background: #FFF1F2; color: #BE123C; border-color: #FECDD3; 
    animation: soft-pulse 2s infinite; 
}
.s-nettoyage { 
    background: #F8FAFC; color: #475569; border-color: #CBD5E0; 
    border-style: dashed;
}

@keyframes soft-pulse {
    0% { background: #FFF1F2; }
    50% { background: #FFE4E6; }
    100% { background: #FFF1F2; }
}

.patient-icon { font-size: 1.3rem; margin-bottom: 2px; }
.patient-id { font-size: 0.5rem; color: #64748B; font-weight: 400; }

/* PROFESSIONAL LOG */
.log-box { 
    background: #1E293B; color: #E2E8F0; font-family: 'JetBrains Mono', monospace; 
    padding: 15px; border-radius: 10px; height: 550px; overflow-y: auto; 
    border: 1px solid #334155; font-size: 0.7rem; line-height: 1.4;
}
.log-entry { 
    border-bottom: 1px solid #334155; padding: 8px 0;
}
.log-entry:last-child { border-bottom: none; }

/* Progress Indication */
.hud-progress-bg { width: 100%; height: 4px; background: #E2E8F0; border-radius: 2px; margin-bottom: 12px; overflow: hidden; }
.hud-progress-fill { height: 100%; transition: width 0.6s ease; background: #0EA5E9; }

/* Sidebar Adjustment */
[data-testid="stSidebar"] { background-color: #FFFFFF; border-right: 1px solid #E2E8F0; }
</style>
""", unsafe_allow_html=True)

# Navigation
if st.button("← Menu Principal"): st.switch_page("pages/optimiseur.py")

st.markdown("""
    <div style="text-align: center; padding: 20px 0; border-bottom: 2px solid #E2E8F0; margin-bottom: 40px; background: white; border-radius: 12px; box-shadow: 0 1px 2px rgba(0,0,0,0.05);">
        <h1 style="font-size: 2.2rem; font-weight: 700; color: #0F172A; margin: 0;">
            🏥 CHU NEXUS <span style="color: #0EA5E9; font-weight: 300;">| CLINICAL HUD</span>
        </h1>
        <p style="color: #64748B; font-size: 0.9rem; margin-top: 5px; font-weight: 400;">
            Plateforme de Surveillance en Temps Réel • Jumeau Numérique Hospitalier
        </p>
    </div>
""", unsafe_allow_html=True)

# Capacités
cap_lits = st.session_state.get("cap_lits", 50)
cap_urg = st.session_state.get("cap_urg", 12)
cap_chi = st.session_state.get("cap_chi", 8)
cap_inf = st.session_state.get("cap_inf", 15)

# Sidebar
st.sidebar.header("🎛️ Systèmes de Contrôle")
vitesse = st.sidebar.slider("Fréquence de Scan (s)", 0.1, 1.0, 0.3)
duree_simul = st.sidebar.slider("Durée de Mission (H)", 12, 48, 24)

# KPI PLACEHOLDER
kpi_placeholder = st.empty()

# RENDER FUNCTIONS
def render_hud_unit(agents, title, icon, color="#38BDF8"):
    occupied = len([a for a in agents if a["state"] != "libre"])
    total = len(agents)
    percent = (occupied / total * 100) if total > 0 else 0
    
    html = f"""
    <div class="hud-card">
        <div class="hud-title">{icon} {title}</div>
        <div style="font-size: 0.7rem; color: #94A3B8; margin-bottom: 5px;">Charge : {occupied}/{total}</div>
        <div class="hud-progress-bg"><div class="hud-progress-fill" style="width:{percent}%; background:{color}; box-shadow: 0 0 10px {color}"></div></div>
        <div class="ent-grid">
    """
    for a in agents:
        st_class = f"s-{a['state']}"
        # Priorité à l'icône du patient si présent, sinon icône de l'unité/agent
        p_icon = a["patient"]["icon"] if a.get("patient") else a.get("icon", icon)
        label = a.get("patient", {}).get("id", "") if a.get("patient") else a.get("id", "")
        html += f'<div class="ent-card {st_class}"><div class="patient-icon">{p_icon}</div><div class="patient-id">{label}</div></div>'
    html += '</div></div>'
    return html

def render_hud_queue(queue, title, icon):
    html = f"""
    <div class="hud-card">
        <div class="hud-title">{icon} {title} ({len(queue)})</div>
        <div style="font-size: 1.5rem; font-weight: 700; color: #F8FAFC;">{len(queue)} <span style="font-size:0.7rem; color:#94A3B8; font-weight:400">Patients</span></div>
        <div class="ent-grid">
    """
    for p in queue:
        html += f'<div class="ent-card"><div class="patient-icon">{p["icon"]}</div><div class="patient-id">{p["id"]}</div></div>'
    html += '</div></div>'
    return html

# --- INITIALISATION SÉCURISÉE DES SERVICES ---
if "services" not in st.session_state:
    st.session_state.services = [
        {"name": "Urgences", "weight": 3, "bed_cons": 1, "staff_cons": 1.2, "color": "#3B82F6"},
        {"name": "Chirurgie", "weight": 2, "bed_cons": 2, "staff_cons": 2.5, "color": "#E11D48"},
        {"name": "Pédiatrie", "weight": 1, "bed_cons": 1, "staff_cons": 0.8, "color": "#10B981"}
    ]

if st.sidebar.button("▶️ ACTIVER LA SURVEILLANCE", type="primary", use_container_width=True):
    # --- INITIALISATION DYNAMIQUE DES UNITÉS ---
    # On vérifie si la structure des unités correspond aux services actuels
    services_actuels = [s["name"] for s in st.session_state.services]
    unites_ready = "unites" in st.session_state and all(name in st.session_state.unites for name in services_actuels)
    
    if not unites_ready or st.session_state.get("reset_sim_trigger"):
        st.session_state.unites = {}
        st.session_state.queues = {}
        
        for s in st.session_state.services:
            name = s["name"]
            # Capacité par défaut ou récupérée
            cap = 10
            if name == "Urgences": cap = cap_urg
            elif name == "Chirurgie": cap = cap_chi
            elif name == "Pédiatrie": cap = cap_lits
            
            st.session_state.unites[name] = [{"id": i+1, "state": "libre", "timer": 0, "patient": None} for i in range(cap)]
            st.session_state.queues[name] = []
            
        st.session_state.reset_sim_trigger = False

    # Alias pour la lisibilité
    unites = st.session_state.unites
    queues = st.session_state.queues
    q_urg = queues.get("Urgences", [])
    medecins = unites.get("Urgences", [])
    infirmieres = [{"id": i+1, "state": "libre", "timer": 0} for i in range(cap_inf)]
    
    # --- HISTORIQUE DE PERFORMANCE ---
    if "historique" not in st.session_state or st.session_state.get("reset_sim_trigger"):
        st.session_state.historique = []
        # On initialise avec des zéros pour chaque service
        st.session_state.historique.append({
            "Temps": "08:00",
            **{s["name"]: 0 for s in st.session_state.services}
        })

    historique = st.session_state.historique
    p_counter = 2
    p_sortis = 0
    logs = []

    # Layout
    col_main, col_side = st.columns([3, 1])
    with col_main:
        area_1 = st.empty()
        area_2 = st.empty()
    with col_side:
        area_log = st.empty()

    # LOOP
    for t in range(duree_simul):
        time_str = f"H+{(t+8)%24}:00"
        
        # 1. UPDATE TIMERS
        # Mise à jour de TOUTES les unités dynamiques
        for name, agents in unites.items():
            for a in agents:
                if a["timer"] > 0:
                    a["timer"] -= 1
                    if a["timer"] == 0:
                        if a["state"] == "occupe" or a["state"] == "chirurgie":
                            a["state"] = "nettoyage"; a["timer"] = 1; p_sortis += 1
                        else:
                            a["state"] = "libre"; a["patient"] = None

        for inf in infirmieres:
            if inf["timer"] > 0:
                inf["timer"] -= 1
                if inf["timer"] == 0: inf["state"] = "libre"

        # 2. ARRIVÉES (Plus fréquentes pour voir la file)
        total_opt = st.session_state.get("opt_x1", 20) + st.session_state.get("opt_x2", 10) + st.session_state.get("opt_x3", 10)
        nb_in = random.randint(2, 5) # Augmentation des arrivées
        for _ in range(nb_in):
            p_counter += 1
            q_urg.append({"id": p_counter, "path": "urg", "icon": random.choice(["🤒", "🤕", "🚑"])})

        # 3. LOGIQUE CLINIQUE
        # -- ÉTAPE 1: URGENCES (CONSULTATION & ORIENTATION) --
        for m in medecins:
            if m["state"] == "libre" and q_urg:
                p = q_urg.pop(0)
                m["state"] = "occupe"; m["timer"] = random.randint(2, 4); m["patient"] = p
                
                # Orientation dynamique vers les autres services
                autres_services = [s for s in st.session_state.services if s["name"] != "Urgences"]
                if not autres_services:
                    p_sortis += 1
                    logs.append(f"<div class='log-entry'>[{time_str}] ✅ Patient {p['id']} guéri (Urgences).</div>")
                else:
                    r = random.random()
                    if r < 0.3:
                        p_sortis += 1
                        logs.append(f"<div class='log-entry'>[{time_str}] ✅ Patient {p['id']} guéri (Urgences).</div>")
                    else:
                        # Choisir un service au hasard parmi les autres
                        target_s = random.choice(autres_services)
                        p["icon"] = "🛌" if target_s["name"] != "Chirurgie" else "🩺"
                        queues[target_s["name"]].append(p)
                        logs.append(f"<div class='log-entry' style='border-left-color:{target_s['color']}'>[{time_str}] ➡️ Patient {p['id']} -> {target_s['name']}.</div>")

        # -- ÉTAPES SUIVANTES: TRAITEMENT DANS LES UNITÉS DYNAMIQUES --
        for s in st.session_state.services:
            if s["name"] == "Urgences": continue
            
            target_unit = unites[s["name"]]
            target_queue = queues[s["name"]]
            
            for agent in target_unit:
                if agent["state"] == "libre" and target_queue:
                    # Besoin d'une infirmière pour les soins ?
                    inf_lib = next((inf for inf in infirmieres if inf["state"] == "libre"), None)
                    if inf_lib:
                        p = target_queue.pop(0)
                        agent["state"] = "occupe" if s["name"] != "Chirurgie" else "chirurgie"
                        agent["patient"] = p
                        agent["timer"] = random.randint(3, 6)
                        inf_lib["state"] = "occupe"; inf_lib["timer"] = agent["timer"]
                        if s["name"] == "Chirurgie":
                            logs.append(f"<div class='log-entry' style='border-left-color:{s['color']}'>[{time_str}] ⚕️ OPÉRATION Patient {p['id']}.</div>")

        # Enregistrement de l'historique (tous les services)
        entry = {"Temps": time_str}
        for s in st.session_state.services:
            occ = len(queues[s["name"]]) + len([a for a in unites[s["name"]] if a["state"] in ["occupe", "chirurgie"]])
            entry[s["name"]] = occ
        historique.append(entry)
        if len(historique) > 50: historique.pop(0) # Garder les 50 derniers points

        # Calcul du status global
        total_patients = sum([entry[s["name"]] for s in st.session_state.services])
        total_cap = cap_lits + cap_chi + cap_urg
        occ_rate = (total_patients / total_cap) * 100 if total_cap > 0 else 0
        
        status_class = "status-normal"
        status_text = "🟢 SITUATION SOUS CONTRÔLE"
        if occ_rate > 70: status_class = "status-warning"; status_text = "🟠 CHARGE ÉLEVÉE"
        if occ_rate > 90: status_class = "status-critical"; status_text = "🔴 SATURATION CRITIQUE"

        # Affichage du header de surveillance (Badge + Horloge)
        st.markdown(f"""
            <div style="display:flex; align-items:center;">
                <div class="status-badge {status_class}">{status_text} (Occupation: {int(occ_rate)}%)</div>
                <div class="mission-clock">🕒 SCAN TIME: {time_str}</div>
            </div>
        """, unsafe_allow_html=True)

        # Affichage des KPIs dynamiques
        kpi_cols = st.columns(len(st.session_state.services) + 1)
        for i, s in enumerate(st.session_state.services):
            current_total = len(queues[s["name"]]) + len([a for a in unites[s["name"]] if a["state"] in ["occupe", "chirurgie"]])
            with kpi_cols[i]:
                st.markdown(f'<div class="kpi-box"><span class="kpi-val" style="color:{s["color"]}">{current_total}</span><span class="kpi-lab">{s["name"]}</span></div>', unsafe_allow_html=True)
        with kpi_cols[-1]:
            st.markdown(f'<div class="kpi-box"><span class="kpi-val" style="color:#F59E0B">{p_sortis}</span><span class="kpi-lab">Vies Sauvées</span></div>', unsafe_allow_html=True)

        with area_1:
            st.markdown(f'<div style="display:flex; gap:20px;">' + 
                        f'<div style="flex:1">{render_hud_queue(q_urg, "URGENCES", "🚑")}</div>' + 
                        f'<div style="flex:1">{render_hud_unit(medecins, "CORPS MÉDICAL", "👨‍⚕️", "#F59E0B")}</div>' + 
                        f'</div>', unsafe_allow_html=True)
            
        with area_2:
            # Affichage dynamique des autres services en grille
            autres_s = [s for s in st.session_state.services if s["name"] != "Urgences"]
            if autres_s:
                cols_count = min(3, len(autres_s))
                rows = [autres_s[i:i + cols_count] for i in range(0, len(autres_s), cols_count)]
                for row_s in rows:
                    html_row = '<div style="display:flex; gap:20px; margin-bottom:20px;">'
                    for s in row_s:
                        icon = "🩺" if s["name"] == "Chirurgie" else "🛌"
                        html_row += f'<div style="flex:1">{render_hud_unit(unites[s["name"]], s["name"].upper(), icon, s["color"])}</div>'
                    html_row += '</div>'
                    st.markdown(html_row, unsafe_allow_html=True)
        
        # --- ZONE GRAPHIQUE DE PERFORMANCE ---
        st.markdown("---")
        c_map, c_log = st.columns([2, 1])
        
        with c_map:
            st.markdown("#### 📈 Évolution de la Charge par Service")
            df_hist = pd.DataFrame(historique)
            # Graphique Plotly pour plus de professionnalisme
            fig_perf = px.line(df_hist, x="Temps", y=[s["name"] for s in st.session_state.services],
                               color_discrete_map={s["name"]: s["color"] for s in st.session_state.services},
                               template="plotly_white")
            fig_perf.update_layout(
                margin=dict(l=20, r=20, t=20, b=20),
                height=300,
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
            )
            st.plotly_chart(fig_perf, use_container_width=True)

        with c_log:
            st.markdown("#### 📜 Journal des Opérations")
            st.markdown(f'<div class="log-box">{"".join(logs[::-1])}</div>', unsafe_allow_html=True)
        time.sleep(vitesse)
        
    st.balloons()
    st.success("🏁 Surveillance Terminée")
