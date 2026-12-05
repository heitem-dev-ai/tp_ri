import csv
import json
import os

import matplotlib.pyplot as plt

import chargement
import evaluation
import indexation
import pretraitement
import stockage


DOSSIER_CORPUS = os.path.join(os.path.dirname(__file__), "corpus_reuters")
DOSSIER_SORTIE = os.path.join(os.path.dirname(__file__), "experiences_phase2")
ETAPES = ["tag_cleaning", "normalisation", "stopwords", "stemming"]

QUERIES_DESC = {
    "earn": "corporate profits earnings income",
    "acq": "acquisition merger takeover stake",
    "money-fx": "foreign exchange currency markets",
    "grain": "grain wheat corn agricultural crops",
    "crude": "crude oil petroleum production",
    "trade": "international trade import export",
    "interest": "interest rates bank lending",
    "ship": "shipping vessels ports freight",
    "wheat": "wheat crops agricultural harvest",
    "corn": "corn crops maize agricultural harvest",
}


def assurer_dossiers():
    os.makedirs(DOSSIER_SORTIE, exist_ok=True)
    os.makedirs(os.path.join(DOSSIER_SORTIE, "trec"), exist_ok=True)
    os.makedirs(os.path.join(DOSSIER_SORTIE, "graphiques"), exist_ok=True)
    os.makedirs(os.path.join(DOSSIER_SORTIE, "tableaux"), exist_ok=True)


def moyenne_p_at_k(ranking, qrels, k):
    valeurs = []
    for query_id, items in ranking.items():
        valeurs.append(evaluation.precision_at(
            items, qrels.get(query_id, set()), k
        ))
    return sum(valeurs) / len(valeurs) if valeurs else 0.0


def generer_graphique_courbes_cosinus(resultats):
    dossier = os.path.join(DOSSIER_SORTIE, "graphiques")
    for forme, queries in (
        ("Q-nom", {classe: classe for classe in chargement.CLASSES_REUTERS}),
        ("Q-desc", QUERIES_DESC),
    ):
        plt.figure(figsize=(9, 6))
        for modele in ("bow", "f", "tf", "tfidf"):
            ranking, per_query = resultats[(forme, modele, "cosinus")]
            courbe = evaluation.moyennes(per_query)["interpolated"]
            rappel = [i / 10 for i in range(11)]
            plt.plot(rappel, courbe, marker="o", label=modele.upper())
        plt.xlabel("Rappel")
        plt.ylabel("Précision interpolée")
        plt.title(f"Comparaison des modèles - cosinus - {forme}")
        plt.grid(True, alpha=0.3)
        plt.legend()
        plt.savefig(
            os.path.join(dossier, f"courbes_modeles_cosinus_{forme}.png"),
            dpi=150,
            bbox_inches="tight",
        )
        plt.close()


def generer_graphique_courbes_matching(resultats):
    dossier = os.path.join(DOSSIER_SORTIE, "graphiques")
    methodes = (
        "cosinus", "produit_scalaire", "dice",
        "jaccard", "euclidienne", "booleen_et", "booleen_ou",
    )
    for forme in ("Q-nom", "Q-desc"):
        plt.figure(figsize=(9, 6))
        for matching in methodes:
            cle = (forme, "tfidf", matching)
            if cle not in resultats:
                continue
            ranking, per_query = resultats[cle]
            courbe = evaluation.moyennes(per_query)["interpolated"]
            rappel = [i / 10 for i in range(11)]
            plt.plot(rappel, courbe, marker="o", label=matching)
        plt.xlabel("Rappel")
        plt.ylabel("Précision interpolée")
        plt.title(f"Comparaison des matching - TF-IDF - {forme}")
        plt.grid(True, alpha=0.3)
        plt.legend()
        plt.savefig(
            os.path.join(dossier, f"courbes_matching_tfidf_{forme}.png"),
            dpi=150,
            bbox_inches="tight",
        )
        plt.close()


def generer_histogrammes_ap(resultats, forme="Q-desc"):
    dossier = os.path.join(DOSSIER_SORTIE, "graphiques")
    fig, axes = plt.subplots(2, 2, figsize=(13, 9))
    for ax, modele in zip(axes.flat, ("bow", "f", "tf", "tfidf")):
        ranking, per_query = resultats[(forme, modele, "cosinus")]
        requetes = list(per_query)
        ap = [per_query[query]["ap"] for query in requetes]
        ax.bar(requetes, ap)
        ax.set_title(f"AP par requête - {modele.upper()} - cosinus")
        ax.tick_params(axis="x", labelrotation=45)
        ax.set_ylabel("AP")
    fig.tight_layout()
    fig.savefig(
        os.path.join(dossier, f"histogramme_AP_modeles_{forme}.png"),
        dpi=150,
        bbox_inches="tight",
    )
    plt.close(fig)


def generer_courbes_p_at_k(resultats, qrels, forme="Q-desc"):
    dossier = os.path.join(DOSSIER_SORTIE, "graphiques")
    plt.figure(figsize=(9, 6))
    for modele in ("bow", "f", "tf", "tfidf"):
        ranking, per_query = resultats[(forme, modele, "cosinus")]
        courbe = [
            moyenne_p_at_k(ranking, qrels, k)
            for k in range(1, 51)
        ]
        plt.plot(range(1, 51), courbe, label=modele.upper())
    plt.xlabel("k")
    plt.ylabel("P@k moyen")
    plt.title(f"Courbe P@k - cosinus - {forme}")
    plt.grid(True, alpha=0.3)
    plt.legend()
    plt.savefig(
        os.path.join(dossier, f"courbe_P_at_k_modeles_{forme}.png"),
        dpi=150,
        bbox_inches="tight",
    )
    plt.close()


def evaluer_tout(documents, classes_documents, index):
    assurer_dossiers()
    qrels = evaluation.charger_qrels(classes_documents)
    queries_nom = {classe: classe for classe in chargement.CLASSES_REUTERS}

    resultats = {}
    lignes_tableau = []

    configurations = evaluation.grille_complete()
    for forme, queries in (
        ("Q-nom", queries_nom),
        ("Q-desc", QUERIES_DESC),
    ):
        for modele, matching in configurations:
            try:
                ranking, per_query = evaluation.evaluer_configuration(
                    index, ETAPES, qrels, queries,
                    modele=modele, matching=matching,
                )
            except ValueError:
                continue
            moyennes = evaluation.moyennes(per_query)
            cle = (forme, modele, matching)
            resultats[cle] = (ranking, per_query)

            nom_run = f"{forme}_{modele}_{matching}.txt"
            evaluation.exporter_run(
                ranking,
                f"{forme}-{modele}-{matching}",
                os.path.join(DOSSIER_SORTIE, "trec", nom_run),
            )

            lignes_tableau.append({
                "requete": forme,
                "modele": modele,
                "matching": matching,
                "MAP": moyennes["map"],
                "P@10": moyennes["p_at_10"],
                "R-precision": moyennes["r_precision"],
                "MRR": moyennes["mrr"],
                "nDCG@10": moyennes["ndcg10"],
            })

    chemin_tableau = os.path.join(
        DOSSIER_SORTIE, "tableaux", "tableau_recapitulatif.csv"
    )
    with open(chemin_tableau, "w", encoding="utf-8-sig", newline="") as fichier:
        champs = (
            "requete", "modele", "matching", "MAP",
            "P@10", "R-precision", "MRR", "nDCG@10",
        )
        writer = csv.DictWriter(fichier, fieldnames=champs)
        writer.writeheader()
        writer.writerows(lignes_tableau)

    evaluation.exporter_qrels(
        qrels, os.path.join(DOSSIER_SORTIE, "qrels.txt")
    )
    evaluation.exporter_queries(
        {"Q-nom": queries_nom, "Q-desc": QUERIES_DESC},
        os.path.join(DOSSIER_SORTIE, "queries.json"),
    )

    generer_graphique_courbes_cosinus(resultats)
    generer_graphique_courbes_matching(resultats)
    generer_histogrammes_ap(resultats)
    generer_courbes_p_at_k(resultats, qrels)

    return resultats, qrels, lignes_tableau


def principal():
    documents, classes_documents = chargement.charger_corpus_reuters(
        DOSSIER_CORPUS,
        nb_max=1000,
        classes_voulues=chargement.CLASSES_REUTERS,
    )
    docs_tokens = {
        newid: pretraitement.appliquer_pipeline(texte, ETAPES)
        for newid, texte in documents.items()
    }
    ids_docs = list(documents)
    index = indexation.construire_index(docs_tokens, ids_docs)

    dossier_index = os.path.join(DOSSIER_SORTIE, "index")
    stockage.sauvegarder_index(index, dossier_index, ETAPES)
    with open(os.path.join(dossier_index, "documents.json"), "w", encoding="utf-8") as fichier:
        json.dump(documents, fichier, indent=2, ensure_ascii=False)
    chargement.exporter_classes_json(
        classes_documents, os.path.join(dossier_index, "classes.json")
    )

    resultats, qrels, tableau = evaluer_tout(
        documents, classes_documents, index
    )
    rapport = {
        "nb_documents": len(documents),
        "nb_classes": len(set(
            classe
            for classes in classes_documents.values()
            for classe in classes
            if classe in chargement.CLASSES_REUTERS
        )),
        "classes_documents": {
            classe: sum(classe in classes for classes in classes_documents.values())
            for classe in chargement.CLASSES_REUTERS
        },
        "nb_configurations_evaluees": len(tableau),
    }
    with open(
        os.path.join(DOSSIER_SORTIE, "resume_experience.json"),
        "w",
        encoding="utf-8",
    ) as fichier:
        json.dump(rapport, fichier, indent=2, ensure_ascii=False)
    print(json.dumps(rapport, indent=2, ensure_ascii=False))
    print("Sortie :", DOSSIER_SORTIE)


if __name__ == "__main__":
    principal()
