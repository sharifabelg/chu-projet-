"""
Implémentation manuelle de la méthode du Simplexe avec enregistrement
des itérations (tableaux) et résolution du problème dual.
"""
import numpy as np
import pandas as pd


def simplex_tableaux(c, A_ub, b_ub, constraint_names, var_names=None, is_maximization=True):
    """
    Résout un PL sous forme standard par la méthode du Simplexe (Big-M pour ≥).
    Enregistre chaque itération du tableau pour affichage pédagogique.

    Paramètres:
        c            : coefficients de la fonction objectif (forme originale, PAS négativée)
        A_ub         : matrice des contraintes (≤)
        b_ub         : second membre
        constraint_names : noms des contraintes
        var_names    : noms des variables de décision
        is_maximization : True pour max, False pour min

    Retourne:
        dict avec : tableaux (liste de DataFrames), solution, objective, iterations, success
    """
    if var_names is None:
        var_names = [f"x{i+1}" for i in range(len(c))]

    A = np.array(A_ub, dtype=float)
    b = np.array(b_ub, dtype=float)
    c_obj = np.array(c, dtype=float)

    m, n = A.shape  # m contraintes, n variables de décision

    # --- Gestion des b_i négatifs (multiplier la ligne par -1 et inverser le sens) ---
    need_surplus = []  # indices des contraintes qui ont b<0 (deviennent ≥ après inversion)
    for i in range(m):
        if b[i] < 0:
            A[i] = -A[i]
            b[i] = -b[i]
            need_surplus.append(i)

    # --- Construction du tableau avec variables d'écart / surplus / artificielles ---
    num_slack = m
    num_artificial = len(need_surplus)

    # Total des colonnes : n (décision) + m (écart/surplus) + num_artificial (artificielles) + 1 (RHS)
    total_vars = n + num_slack + num_artificial

    # Noms des colonnes
    col_names = list(var_names)
    slack_names = []
    for i in range(m):
        if i in need_surplus:
            slack_names.append(f"s{i+1}(surplus)")
        else:
            slack_names.append(f"s{i+1}")
    col_names += slack_names

    art_names = []
    art_indices = []
    for idx, i in enumerate(need_surplus):
        art_name = f"a{idx+1}"
        art_names.append(art_name)
        art_indices.append(i)
    col_names += art_names
    col_names.append("RHS")

    # Initialiser le tableau
    tableau = np.zeros((m + 1, total_vars + 1))

    # Remplir les coefficients des variables de décision
    for i in range(m):
        tableau[i, :n] = A[i]

    # Remplir les variables d'écart / surplus
    for i in range(m):
        if i in need_surplus:
            tableau[i, n + i] = -1  # surplus (-s)
        else:
            tableau[i, n + i] = 1   # slack (+s)

    # Remplir les variables artificielles
    for idx, i in enumerate(need_surplus):
        tableau[i, n + num_slack + idx] = 1  # artificielle

    # Remplir le second membre
    tableau[:m, -1] = b

    # --- Fonction objectif (dernière ligne) ---
    BIG_M = 1e6

    if is_maximization:
        # max Z = c^T x  =>  Z - c^T x = 0  =>  dernière ligne: -c
        tableau[-1, :n] = -c_obj
    else:
        # min W = c^T x  =>  -W + c^T x = 0  =>  on maximise -W
        # donc dernière ligne: c (car on maximise -W => max(-W) => coeff = c dans la ligne Z)
        tableau[-1, :n] = c_obj

    # Pénalités Big-M pour les variables artificielles
    for idx, i in enumerate(need_surplus):
        tableau[-1, n + num_slack + idx] = BIG_M
        # Éliminer la variable artificielle de la ligne objectif
        tableau[-1] -= BIG_M * tableau[i]

    # Variables de base initiales
    basis = []
    for i in range(m):
        if i in need_surplus:
            # La variable de base est l'artificielle
            idx_in_surplus = need_surplus.index(i)
            basis.append(n + num_slack + idx_in_surplus)
        else:
            basis.append(n + i)

    # --- Itérations du Simplexe ---
    tableaux_list = []
    max_iter = 100

    def make_df(tab, basis_indices, iteration):
        """Crée un DataFrame lisible pour un tableau."""
        rows = []
        basis_names_list = []
        for idx in basis_indices:
            if idx < len(col_names) - 1:
                basis_names_list.append(col_names[idx])
            else:
                basis_names_list.append(f"var_{idx}")

        for i in range(m):
            row_data = {col: round(tab[i, j], 4) for j, col in enumerate(col_names)}
            row_data["Base"] = basis_names_list[i]
            rows.append(row_data)

        # Ligne Z
        z_row = {col: round(tab[-1, j], 4) for j, col in enumerate(col_names)}
        z_row["Base"] = "Z"
        rows.append(z_row)

        df = pd.DataFrame(rows)
        # Réorganiser les colonnes
        cols_order = ["Base"] + [c for c in col_names]
        df = df[cols_order]
        return df

    # Sauvegarder le tableau initial
    tableaux_list.append({
        "iteration": 0,
        "titre": "Tableau Initial",
        "df": make_df(tableau, basis, 0),
        "pivot_col": None,
        "pivot_row": None
    })

    for iteration in range(1, max_iter + 1):
        # Trouver la colonne pivot (coefficient le plus négatif dans la ligne Z)
        z_row = tableau[-1, :-1]
        pivot_col = np.argmin(z_row)

        if z_row[pivot_col] >= -1e-8:
            # Optimalité atteinte
            break

        # Trouver la ligne pivot (rapport minimum)
        ratios = []
        for i in range(m):
            if tableau[i, pivot_col] > 1e-8:
                ratios.append(tableau[i, -1] / tableau[i, pivot_col])
            else:
                ratios.append(np.inf)

        pivot_row = np.argmin(ratios)

        if ratios[pivot_row] == np.inf:
            # Problème non borné
            return {
                "success": False,
                "message": "Problème non borné",
                "tableaux": tableaux_list
            }

        # Pivot
        pivot_element = tableau[pivot_row, pivot_col]
        tableau[pivot_row] /= pivot_element

        for i in range(m + 1):
            if i != pivot_row:
                tableau[i] -= tableau[i, pivot_col] * tableau[pivot_row]

        basis[pivot_row] = pivot_col

        # Sauvegarder ce tableau
        entering = col_names[pivot_col] if pivot_col < len(col_names) - 1 else f"var_{pivot_col}"
        leaving = col_names[basis[pivot_row]] if basis[pivot_row] < len(col_names) - 1 else f"var_{basis[pivot_row]}"

        tableaux_list.append({
            "iteration": iteration,
            "titre": f"Itération {iteration} — {entering} entre en base",
            "df": make_df(tableau, basis, iteration),
            "pivot_col": pivot_col,
            "pivot_row": pivot_row
        })

    # --- Extraire la solution ---
    solution = np.zeros(n)
    for i, b_idx in enumerate(basis):
        if b_idx < n:
            solution[b_idx] = tableau[i, -1]

    # Vérifier si des variables artificielles sont encore en base avec une valeur > 0
    has_artificial_in_basis = False
    for i, b_idx in enumerate(basis):
        if b_idx >= n + num_slack:
            if tableau[i, -1] > 1e-6:
                has_artificial_in_basis = True
                break

    if has_artificial_in_basis:
        return {
            "success": False,
            "message": "Problème infaisable (variables artificielles en base)",
            "tableaux": tableaux_list
        }

    obj_val = tableau[-1, -1]
    if is_maximization:
        obj_val = obj_val  # déjà Z
    else:
        obj_val = -obj_val  # on avait maximisé -W, donc W = -(-W)

    return {
        "success": True,
        "solution": [round(v, 4) for v in solution],
        "objective": round(obj_val, 4),
        "tableaux": tableaux_list,
        "iterations": len(tableaux_list) - 1,
        "basis_final": [col_names[b] if b < len(col_names) - 1 else f"var_{b}" for b in basis]
    }


def compute_dual(c, A_ub, b_ub, constraint_names, var_names=None, is_maximization=True):
    """
    Calcule et retourne la formulation du problème dual.

    Primal (Max):  max Z = c^T x  s.t.  Ax ≤ b, x ≥ 0
    Dual:          min W = b^T y  s.t.  A^T y ≥ c, y ≥ 0

    Primal (Min):  min W = c^T x  s.t.  Ax ≤ b (sauf ≥ pour certaines), x ≥ 0
    Dual:          max Z = b^T y  s.t.  A^T y ≤ c (sauf ≥ pour certaines), y ≥ 0

    Retourne un dict avec la formulation LaTeX et la solution du dual.
    """
    if var_names is None:
        var_names = [f"x{i+1}" for i in range(len(c))]

    A = np.array(A_ub, dtype=float)
    b = np.array(b_ub, dtype=float)
    c_vec = np.array(c, dtype=float)

    m, n = A.shape

    # Variables duales
    dual_var_names = [f"y_{{{i+1}}}" for i in range(m)]

    # --- Formulation du Dual ---
    if is_maximization:
        # Primal: max c^T x, Ax ≤ b, x ≥ 0
        # Dual:   min b^T y, A^T y ≥ c, y ≥ 0
        dual_type = "Minimisation"
        dual_obj_label = "\\min"
        dual_constraint_sign = "\\geq"

        # Objectif dual : b^T y
        dual_obj_coeffs = b.copy()
        # Contraintes duales : A^T y ≥ c
        dual_A = A.T
        dual_b = c_vec.copy()
        dual_is_max = False
    else:
        # Primal: min c^T x, Ax ≤ b, x ≥ 0
        # Équivalent standard: min c^T x, (-A)x ≥ (-b), x ≥ 0
        # Dual:   max (-b)^T y, (-A)^T y ≤ c, y ≥ 0
        dual_type = "Maximisation"
        dual_obj_label = "\\max"
        dual_constraint_sign = "\\leq"

        dual_obj_coeffs = -b.copy()
        dual_A = -A.T
        dual_b = c_vec.copy()
        dual_is_max = True

    # Construire les LaTeX
    # Objectif
    obj_terms = []
    for i in range(m):
        coeff = dual_obj_coeffs[i]
        if coeff == int(coeff):
            coeff = int(coeff)
        if i == 0:
            obj_terms.append(f"{coeff}y_{{{i+1}}}")
        else:
            if coeff >= 0:
                obj_terms.append(f"+ {coeff}y_{{{i+1}}}")
            else:
                obj_terms.append(f"- {abs(coeff)}y_{{{i+1}}}")

    obj_str = " ".join(obj_terms)
    obj_var = "W_D" if not dual_is_max else "Z_D"
    obj_latex = f"{dual_obj_label} \\; {obj_var} = {obj_str}"

    # Contraintes
    constraint_latexes = []
    for j in range(n):
        terms = []
        for i in range(m):
            coeff = dual_A[j, i]
            if coeff == int(coeff):
                coeff = int(coeff)
            if i == 0:
                if coeff == 1:
                    terms.append(f"y_{{{i+1}}}")
                elif coeff == -1:
                    terms.append(f"-y_{{{i+1}}}")
                elif coeff == 0:
                    terms.append("0")
                else:
                    terms.append(f"{coeff}y_{{{i+1}}}")
            else:
                if coeff == 0:
                    continue
                elif coeff == 1:
                    terms.append(f"+ y_{{{i+1}}}")
                elif coeff == -1:
                    terms.append(f"- y_{{{i+1}}}")
                elif coeff > 0:
                    terms.append(f"+ {coeff}y_{{{i+1}}}")
                else:
                    terms.append(f"- {abs(coeff)}y_{{{i+1}}}")

        lhs = " ".join(terms) if terms else "0"
        rhs = dual_b[j]
        if rhs == int(rhs):
            rhs = int(rhs)
        constraint_latexes.append(f"{lhs} {dual_constraint_sign} {rhs}")

    # Résoudre le dual via le simplexe aussi
    # Pour le dual, on formule en ≤ standard
    if dual_is_max:
        # max b^T y, A^T y ≤ c, y ≥ 0
        dual_c_for_simplex = dual_obj_coeffs
        dual_A_for_simplex = dual_A.tolist()
        dual_b_for_simplex = dual_b.tolist()
        dual_cnames = [f"Contrainte duale {j+1} ({var_names[j]})" for j in range(n)]
        dual_varnames = [f"y{i+1}" for i in range(m)]
        dual_result = simplex_tableaux(
            dual_c_for_simplex, dual_A_for_simplex, dual_b_for_simplex,
            dual_cnames, dual_varnames, is_maximization=True
        )
    else:
        # min b^T y, A^T y ≥ c, y ≥ 0
        # Convertir en ≤ : -A^T y ≤ -c
        dual_A_leq = (-dual_A).tolist()
        dual_b_leq = (-dual_b).tolist()
        dual_c_for_simplex = dual_obj_coeffs
        dual_cnames = [f"Contrainte duale {j+1} ({var_names[j]})" for j in range(n)]
        dual_varnames = [f"y{i+1}" for i in range(m)]
        dual_result = simplex_tableaux(
            dual_c_for_simplex, dual_A_leq, dual_b_leq,
            dual_cnames, dual_varnames, is_maximization=False
        )

    return {
        "dual_type": dual_type,
        "obj_latex": obj_latex,
        "constraint_latexes": constraint_latexes,
        "non_negativity_latex": ", ".join([f"y_{{{i+1}}}" for i in range(m)]) + " \\geq 0",
        "dual_result": dual_result,
        "primal_constraint_names": constraint_names,
        "dual_var_names": dual_var_names
    }
