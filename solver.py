import numpy as np
from scipy.optimize import linprog

def solve_model(c, A_ub, b_ub, constraint_names, is_maximization=True):
    """
    Résout le problème de programmation linéaire avec SciPy.
    Extrait également les prix marginaux (analyse duale).
    """
    # Bornes : toutes les variables >= 0
    bounds = [(0, None) for _ in range(len(c))]
    
    # Résolution via la méthode HiGHS
    res = linprog(c, A_ub=A_ub, b_ub=b_ub, bounds=bounds, method="highs")
    
    if not res.success:
        return {"success": False, "message": "Aucune solution optimale trouvée."}
    
    # Récupération des valeurs
    x_opt = [round(val, 2) for val in res.x]
    
    # Calcul des contraintes (A * x)
    used_resources = np.dot(A_ub, res.x)
    
    # Récupération des prix marginaux (dualité)
    try:
        marginals = res.ineqlin.marginals
    except AttributeError:
        marginals = [0] * len(b_ub)
        
    active_constraints = []
    inactive_constraints = []
    
    for i, name in enumerate(constraint_names):
        usage = used_resources[i]
        limit = b_ub[i]
        
        # Pour le modèle 2 (demande minimale), la limite est négative dans la matrice
        if name == "Demande Minimale":
            usage = -usage
            limit = -limit
            
        marge = round(limit - usage, 2)
        
        # Le prix marginal absolu nous donne le gain par unité supplémentaire
        prix_marginal = abs(round(marginals[i], 2))
        
        info = {
            "name": name,
            "usage": round(usage, 2),
            "limit": round(limit, 2),
            "marge": marge,
            "prix_marginal": prix_marginal
        }
        
        if abs(marge) < 1e-5:
            active_constraints.append(info)
        else:
            inactive_constraints.append(info)
            
    # Valeur objective
    obj_val = -res.fun if is_maximization else res.fun
    
    return {
        "success": True,
        "x": x_opt,
        "objective": round(obj_val, 2),
        "active_constraints": active_constraints,
        "inactive_constraints": inactive_constraints
    }
