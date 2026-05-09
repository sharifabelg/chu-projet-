"""
Définition des modèles de Programmation Linéaire pour l'optimisation hospitalière.
"""

def get_model_1(cap_urgences=12, cap_chirurgie=8, cap_pediatrie=8, cap_lits=50, cap_infirmiers=120, w1=3, w2=2, w3=1):
    """
    Modèle 1 : Maximisation pondérée des patients traités.
    Z = w1*x1 + w2*x2 + w3*x3
    """
    # Fonction objectif (on minimise -Z dans SciPy)
    c = [-w1, -w2, -w3]
    
    # Contraintes d'inégalité (A * x <= b)
    A_ub = [
        [1, 0, 0],       # Capacité urgences
        [0, 1, 0],       # Capacité chirurgie
        [0, 0, 1],       # Capacité pédiatrie
        [0.3, 2, 1],     # Capacité lits
        [1, 3, 2]        # Capacité infirmiers
    ]
    
    b_ub = [
        cap_urgences,
        cap_chirurgie,
        cap_pediatrie,
        cap_lits,
        cap_infirmiers
    ]
    
    # Noms des contraintes pour l'affichage
    constraint_names = ["Urgences", "Chirurgie", "Pédiatrie", "Lits", "Infirmiers"]
    
    return c, A_ub, b_ub, constraint_names

def get_model_2(cap_urgences=12, cap_chirurgie=8, cap_pediatrie=8, cap_lits=50, cap_infirmiers=120, demande_min=15, w1=2, w2=4, w3=3):
    """
    Modèle 2 : Minimisation pondérée de l'attente globale.
    W = w1*x1 + w2*x2 + w3*x3
    """
    # Fonction objectif (minimisation directe)
    c = [w1, w2, w3]
    
    # Contraintes d'inégalité (A * x <= b)
    A_ub = [
        [1, 0, 0],       
        [0, 1, 0],       
        [0, 0, 1],       
        [0.3, 2, 1],     
        [1, 3, 2],       
        [-1, -1, -1]     # Demande minimale
    ]
    
    b_ub = [
        cap_urgences,
        cap_chirurgie,
        cap_pediatrie,
        cap_lits,
        cap_infirmiers,
        -demande_min
    ]
    
    constraint_names = ["Urgences", "Chirurgie", "Pédiatrie", "Lits", "Infirmiers", "Demande Minimale"]
    
    return c, A_ub, b_ub, constraint_names
def get_dynamic_model(services, global_caps, is_maximization=True, demande_min=None):
    """
    Construit un modèle de PL dynamiquement à partir d'une liste de services.
    chaque service : {"name": str, "weight": float, "bed_cons": float, ...}
    global_caps : {"cap_lits": val, "cap_staff": val, ...}
    """
    n = len(services)
    c = [s["weight"] for s in services]
    if is_maximization:
        c = [-val for val in c]
    
    A_ub = []
    b_ub = []
    c_names = []
    
    # 1. Contraintes de capacités individuelles
    import unicodedata
    def normalize(text):
        return "".join(c for c in unicodedata.normalize('NFD', text) if unicodedata.category(c) != 'Mn').lower().replace(' ', '_')

    for i, s in enumerate(services):
        name_norm = normalize(s['name'])
        cap_key = f"cap_{name_norm}"
        
        if cap_key in global_caps:
            row = [0] * n
            row[i] = 1
            A_ub.append(row)
            b_ub.append(max(0, global_caps[cap_key]))
            c_names.append(f"Limite {s['name']}")
    
    # 2. Ressource partagée : LITS
    A_ub.append([s["bed_cons"] for s in services])
    b_ub.append(global_caps.get("cap_lits", 50))
    c_names.append("Lits Globaux")
    
    # 3. Ressource partagée : STAFF
    A_ub.append([s.get("staff_cons", 0.5) for s in services])
    b_ub.append(max(10, global_caps.get("cap_staff", 120)))
    c_names.append("Staff Médical")

    # 4. Contrainte de DEMANDE MINIMALE (pour la minimisation)
    if not is_maximization and demande_min is not None:
        # Somme(xi) >= demande_min  =>  -Somme(xi) <= -demande_min
        A_ub.append([-1] * n)
        b_ub.append(-demande_min)
        c_names.append("Demande Minimale")
    
    return c, A_ub, b_ub, c_names
