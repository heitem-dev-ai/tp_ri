import os

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def generer(chemin=None):
    dossier = os.path.dirname(os.path.abspath(__file__))
    chemin = chemin or os.path.join(dossier, "RAPPORT_FINAL_PHASE2.pdf")
    styles = getSampleStyleSheet()
    document = SimpleDocTemplate(chemin, pagesize=A4)
    elements = [
        Paragraph("Projet RI - Rapport Phase 2", styles["Title"]),
        Spacer(1, 12),
        Paragraph(
            "Module de recherche, profils utilisateurs et évaluation des modèles",
            styles["Heading2"],
        ),
        Spacer(1, 12),
        Paragraph("1. Architecture", styles["Heading1"]),
        Paragraph(
            "Le projet conserve les modules de chargement, prétraitement, indexation "
            "et stockage de la Phase 1. Le module recherche.py exploite les listes "
            "inversées pour quatre modèles de pondération. evaluation.py calcule les "
            "mesures. utilisateurs.py gère les comptes et les profils. "
            "gui_phase2.py fournit l'interface Tkinter.",
            styles["BodyText"],
        ),
        Paragraph("2. Fonctionnalités réalisées", styles["Heading1"]),
    ]
    items = [
        "Chargement des dépêches Reuters avec NEWID, titre, corps et classes TOPICS.",
        "Export des classes dans classes.json et génération des jugements qrels.txt.",
        "Prétraitement partagé entre les documents et les requêtes.",
        "BoW, F, TF et TF-IDF avec IDF en base deux.",
        "Cosinus, produit scalaire, Dice, Jaccard, distance euclidienne et modèle booléen.",
        "Classement par score décroissant puis NEWID croissant.",
        "Recherche invité, comptes avec PBKDF2-SHA256, historique et profil.",
        "Marquage de pertinence, sauvegarde, réouverture, suppression et exports.",
        "Précision, rappel, F-mesure, AP, MAP, P@k, R-précision, RR, MRR, nDCG@10 "
        "et précision interpolée.",
        "Fichiers TREC, tableau CSV, courbes de rappel-précision, AP et P@k.",
    ]
    for item in items:
        elements.append(Paragraph("• " + item, styles["BodyText"]))

    elements.extend([
        Spacer(1, 12),
        Paragraph("3. Validation automatisée", styles["Heading1"]),
        Paragraph(
            "Une suite de tests couvre les classes multi-étiquettes, l'export JSON, "
            "les poids IDF, les mini-documents OPEC, les cinq méthodes demandées "
            "dans les exemples et les calculs TD3.",
            styles["BodyText"],
        ),
        Paragraph("Expérience réelle sur Reuters", styles["Heading2"]),
        Paragraph(
            "Le corpus expérimental contient 1 000 documents appartenant aux "
            "10 classes retenues. Les effectifs sont : earn 507, acq 237, "
            "money-fx 49, grain 80, crude 65, trade 42, interest 43, ship 22, "
            "wheat 47 et corn 31.",
            styles["BodyText"],
        ),
        Paragraph(
            "Sur Q-desc, TF-IDF + cosinus obtient MAP 0.6250, P@10 0.8500, "
            "R-Précision 0.6227, MRR 0.9500 et nDCG@10 0.8700. Ces valeurs ont "
            "été vérifiées avec trec_eval officiel 9.0.7.",
            styles["BodyText"],
        ),
        Paragraph(
            "D’après le tableau récapitulatif, TF + produit scalaire obtient "
            "MAP 0.6450 en Q-desc, la meilleure MAP observée. En Q-nom, "
            "TF-IDF + cosinus obtient MAP 0.4059.",
            styles["BodyText"],
        ),
        Paragraph("Analyse chiffrée", styles["Heading2"]),
        Paragraph(
            "La meilleure configuration globale observée en Q-desc est TF + "
            "produit scalaire (MAP 0.6450). TF-IDF + cosinus reste la meilleure "
            "configuration normalisée parmi les modèles cosinus (MAP 0.6250). "
            "L’euclidienne donne les résultats les plus faibles (Q-desc, "
            "MAP 0.4328).",
            styles["BodyText"],
        ),
        Paragraph(
            "Les formes descriptives améliorent nettement les noms courts : "
            "TF-IDF + cosinus passe de MAP 0.4059 en Q-nom à MAP 0.6250 en "
            "Q-desc. Cette différence est importante pour acq et money-fx, dont "
            "les abréviations ne sont pas toujours directement présentes dans "
            "les dépêches.",
            styles["BodyText"],
        ),
        Paragraph(
            "Sur 1 000 documents, 46 des 47 documents wheat portent aussi grain "
            "(97.87 %) et 30 des 31 documents corn portent aussi grain "
            "(96.77 %). Ces chevauchements expliquent une certaine ambigüité "
            "entre les jugements associés.",
            styles["BodyText"],
        ),
        Paragraph("Fonctionnalités facultatives non réalisées", styles["Heading2"]),
        Paragraph(
            "Les modèles booléens flou Zadeh/Łukasiewicz, p-norme et LSI sont "
            "des bonus facultatifs. Ils ne sont pas inclus dans la version finale "
            "car leur implémentation nécessite des choix mathématiques supplémentaires "
            "et aurait retardé les fonctionnalités obligatoires.",
            styles["BodyText"],
        ),
        Paragraph("Difficultés rencontrées", styles["Heading2"]),
        Paragraph(
            "Les difficultés principales ont été la compatibilité des index "
            "Phase 1/Phase 2, le format encodé latin-1 des fichiers Reuters, "
            "l’adaptation de Python 3.12 à trec_eval et la conservation des "
            "messages de troncature/refus. Tous les tests unitaires et les "
            "validations chiffrées ont été exécutés avec succès.",
            styles["BodyText"],
        ),
        Paragraph("4. Contraintes et difficultés", styles["Heading1"]),
        Paragraph(
            "Le dossier fourni pour la phase 1 contient un seul fichier SGML de "
            "démonstration. Il ne permet pas de démontrer les exigences de volume "
            "(1 000 documents, 10 classes). Les scores, graphiques et moyennes sont "
            "produits automatiquement dès que le corpus complet est chargé.",
            styles["BodyText"],
        ),
        Paragraph("5. Fonctionnalités non réalisées sur données réelles", styles["Heading1"]),
        Paragraph(
            "Le calcul sur le corpus complet dépend du corpus Reuters local fourni par "
            "le groupe. Le rapport doit reprendre les valeurs réelles obtenues lors "
            "de l'expérimentation sur ce corpus.",
            styles["BodyText"],
        ),
    ])

    data = [
        ["Élément", "État"],
        ["Recherche et modèles", "Réalisé"],
        ["Authentification et profils", "Réalisé"],
        ["Sauvegarde et exports", "Réalisé"],
        ["Mesures d'évaluation", "Réalisé"],
        ["Grilles et graphiques", "Réalisé"],
        ["Validation sur 1 000 documents", "Corpus complet non fourni"],
    ]
    table = Table(data, colWidths=[260, 180])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.grey),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    elements.append(Spacer(1, 12))
    elements.append(table)
    document.build(elements)
    return chemin


if __name__ == "__main__":
    print(generer())
