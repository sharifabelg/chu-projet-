def generate_interpretation(result, is_model_1):
    """
    Génère un texte d'interprétation simple basé sur les résultats.
    """
    if not result["success"]:
        return "Le solveur n'a pas pu trouver de solution."
        
    obj_name = "patients pondérés traités (Z)" if is_model_1 else "heures d'attente cumulées (W)"
    obj_val = result["objective"]
    
    text = f"**Analyse de la solution optimale :**\n\n"
    text += f"Le système a trouvé une solution mathématique optimale. "
    text += f"Pour obtenir un score de **{obj_val} {obj_name}**, l'hôpital doit :\n"
    text += f"- Traiter **{result['x1']} patients** aux Urgences.\n"
    text += f"- Opérer **{result['x2']} patients** en Chirurgie.\n"
    text += f"- Prendre en charge **{result['x3']} patients** en Pédiatrie.\n\n"
    
    return text

def generate_recommendations(result):
    """
    Génère les recommandations basées sur l'analyse duale (prix marginaux).
    """
    if not result["success"]:
        return []
        
    recos = []
    
    # Parcourir toutes les contraintes pour générer les recommandations
    all_constraints = result["active_constraints"] + result["inactive_constraints"]
    
    for c in all_constraints:
        if c['name'] == "Demande Minimale":
            continue
            
        pm = c['prix_marginal']
        if pm > 0:
            if pm >= 3:
                emoji = "🔴"
                niveau = "Priorité Absolue"
            elif pm >= 2:
                emoji = "🟠"
                niveau = "Très Rentable"
            else:
                emoji = "🟡"
                niveau = "Rentable"
                
            recos.append({
                "emoji": emoji,
                "action": f"Ajouter +1 unité à la capacité : **{c['name']}**",
                "gain": f"Gain de +{pm} sur l'objectif",
                "niveau": niveau
            })
        else:
            recos.append({
                "emoji": "🟢",
                "action": f"Ajouter +1 unité à la capacité : **{c['name']}**",
                "gain": "Aucun effet (Ressource non saturée)",
                "niveau": "Inutile"
            })
            
    # Trier les recommandations par prix marginal décroissant (pour mettre les 🔴 en haut)
    # Les '🟢' auront un prix marginal de 0
    all_constraints_sorted = sorted(
        [c for c in all_constraints if c['name'] != "Demande Minimale"],
        key=lambda x: x['prix_marginal'],
        reverse=True
    )
    
    # Régénérer la liste triée
    recos_tri = []
    for c in all_constraints_sorted:
        pm = c['prix_marginal']
        if pm > 0:
            if pm >= 3:
                emoji = "🔴"
            elif pm >= 2:
                emoji = "🟠"
            else:
                emoji = "🟡"
            gain = f"+{pm} sur l'objectif"
        else:
            emoji = "🟢"
            gain = "Aucun effet"
            
        recos_tri.append({
            "emoji": emoji,
            "name": c['name'],
            "gain": gain
        })
        
    return recos_tri
def generate_excel_solver(c, A_ub, b_ub, is_maximization=True):
    """
    Génère un fichier Excel formaté pour le Solveur Excel.
    """
    import io
    import pandas as pd

    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
        workbook  = writer.book
        worksheet = workbook.add_worksheet('Solveur_CHU')
        
        # Formats
        header_fmt = workbook.add_format({'bold': True, 'bg_color': '#D7E4BC', 'border': 1})
        val_fmt = workbook.add_format({'bg_color': '#FFFFCC', 'border': 1})
        formula_fmt = workbook.add_format({'bg_color': '#FFCC99', 'bold': True, 'border': 1})
        
        # 1. Variables de décision
        worksheet.write('A1', 'VARIABLES DE DÉCISION', header_fmt)
        worksheet.write('B2', 'Urgences (x1)', header_fmt)
        worksheet.write('C2', 'Chirurgie (x2)', header_fmt)
        worksheet.write('D2', 'Pédiatrie (x3)', header_fmt)
        
        worksheet.write('A3', 'Valeurs (Cellules à modifier)', header_fmt)
        worksheet.write('B3', 0, val_fmt)
        worksheet.write('C3', 0, val_fmt)
        worksheet.write('D3', 0, val_fmt)
        
        # 2. Fonction Objectif
        obj_name = 'MAXIMISER Z' if is_maximization else 'MINIMISER W'
        worksheet.write('A5', obj_name, header_fmt)
        worksheet.write('B5', abs(c[0]), header_fmt)
        worksheet.write('C5', abs(c[1]), header_fmt)
        worksheet.write('D5', abs(c[2]), header_fmt)
        
        worksheet.write('E4', 'RÉSULTAT OBJECTIF', header_fmt)
        worksheet.write_formula('E5', '=SUMPRODUCT(B3:D3, B5:D5)', formula_fmt)
        
        # 3. Contraintes
        worksheet.write('A7', 'CONTRAINTES', header_fmt)
        worksheet.write('B7', 'Coeff x1', header_fmt)
        worksheet.write('C7', 'Coeff x2', header_fmt)
        worksheet.write('D7', 'Coeff x3', header_fmt)
        worksheet.write('E7', 'LHS (Formule)', header_fmt)
        worksheet.write('F7', 'Signe', header_fmt)
        worksheet.write('G7', 'RHS (Limite)', header_fmt)
        
        constraint_names = ["Urgences", "Chirurgie", "Pédiatrie", "Lits", "Infirmiers", "Demande Min"]
        for i, row in enumerate(A_ub):
            r = 8 + i
            worksheet.write(f'A{r}', constraint_names[i])
            worksheet.write(f'B{r}', row[0])
            worksheet.write(f'C{r}', row[1])
            worksheet.write(f'D{r}', row[2])
            
            # Formule LHS
            worksheet.write_formula(f'E{r}', f'=SUMPRODUCT($B$3:$D$3, B{r}:D{r})', val_fmt)
            
            # Signe & RHS
            sign = '<=' if i < 5 else '>='
            worksheet.write(f'F{r}', sign)
            worksheet.write(f'G{r}', b_ub[i])
            
        # Guide d'utilisation
        worksheet.write('A16', 'GUIDE DU SOLVEUR EXCEL :', header_fmt)
        worksheet.write('A17', '1. Allez dans l\'onglet "Données" > "Solveur"')
        worksheet.write('A18', '2. Objectif à définir : $E$5')
        worksheet.write('A19', f'3. Sélectionner : {"Max" if is_maximization else "Min"}')
        worksheet.write('A20', '4. Cellules variables : $B$3:$D$3')
        worksheet.write('A21', '5. Contraintes : $E$8:$E$13 <= $G$8:$G$13 (ajuster les signes si besoin)')
        worksheet.write('A22', '6. Méthode : Simplexe PL')

    return output.getvalue()
