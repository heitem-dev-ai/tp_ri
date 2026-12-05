import csv
import json
import math
import os
from collections import defaultdict

import recherche


def charger_qrels(classes_documents):
    qrels = defaultdict(set)
    for newid, classes in classes_documents.items():
        for classe in classes:
            qrels[classe].add(str(newid))
    return qrels


def exporter_qrels(qrels, chemin):
    with open(chemin, "w", encoding="utf-8", newline="") as fichier:
        for classe in sorted(qrels):
            for newid in sorted(qrels[classe], key=lambda value: (not value.isdigit(), int(value) if value.isdigit() else value)):
                fichier.write(f"{classe} 0 {newid} 1\n")
    return chemin


def exporter_queries(queries, chemin):
    with open(chemin, "w", encoding="utf-8") as fichier:
        json.dump(queries, fichier, indent=2, ensure_ascii=False)
    return chemin


def exporter_run(ranking, nom_configuration, chemin):
    with open(chemin, "w", encoding="utf-8", newline="") as fichier:
        writer = csv.writer(fichier, delimiter=" ", lineterminator="\n")
        for query_id, items in ranking.items():
            for rang, item in enumerate(items, start=1):
                writer.writerow((
                    query_id, "0", item["newid"], rang,
                    f"{item['score']:.12f}", nom_configuration,
                ))
    return chemin


def precision_recall(ranking, pertinents, k=None):
    ranking = ranking if k is None else ranking[:k]
    if not ranking:
        return 0.0, 0.0, 0.0
    pertinents_recuperees = sum(str(item["newid"]) in pertinents for item in ranking)
    precision = pertinents_recuperees / len(ranking)
    rappel = pertinents_recuperees / len(pertinents) if pertinents else 0.0
    f_mesure = (
        2 * precision * rappel / (precision + rappel)
        if precision + rappel else 0.0
    )
    return precision, rappel, f_mesure


def precision_precision_at_rank(ranking, pertinents):
    total = 0
    valeurs = []
    for rang, item in enumerate(ranking, start=1):
        if str(item["newid"]) in pertinents:
            total += 1
            valeurs.append(total / rang)
    return valeurs


def precision_at(ranking, pertinents, k):
    return sum(str(item["newid"]) in pertinents for item in ranking[:k]) / k


def average_precision(ranking, pertinents):
    if not pertinents:
        return 0.0
    precisions = precision_precision_at_rank(ranking, pertinents)
    return sum(precisions) / len(pertinents)


def r_precision(ranking, pertinents):
    r = len(pertinents)
    if r == 0:
        return 0.0
    return precision_at(ranking, pertinents, r)


def reciprocal_rank(ranking, pertinents):
    for rang, item in enumerate(ranking, start=1):
        if str(item["newid"]) in pertinents:
            return 1.0 / rang
    return 0.0


def precision_rappel_aux_pertinents(ranking, pertinents):
    """Retourne précision et rappel observés à chaque document pertinent."""
    total_pertinents_retrouves = 0
    nombre_pertinents = len(pertinents)
    mesures = []
    for rang, item in enumerate(ranking, start=1):
        if str(item["newid"]) in pertinents:
            total_pertinents_retrouves += 1
            mesures.append({
                "rang": rang,
                "newid": str(item["newid"]),
                "precision": total_pertinents_retrouves / rang,
                "rappel": (
                    total_pertinents_retrouves / nombre_pertinents
                    if nombre_pertinents else 0.0
                ),
            })
    return mesures


def ndcg_at(ranking, pertinents, k=10):
    gain_cumule = 0.0
    gain_ideal = sum(1.0 / math.log2(rang + 1) for rang in range(1, min(k, len(pertinents)) + 1))
    for rang, item in enumerate(ranking[:k], start=1):
        if str(item["newid"]) in pertinents:
            gain_cumule += 1.0 / math.log2(rang + 1)
    return gain_cumule / gain_ideal if gain_ideal else 0.0


def eleven_point_interpolation(ranking, pertinents):
    niveau = [i / 10 for i in range(11)]
    resultat = []
    precisions = []
    trouvees = 0
    for rang, item in enumerate(ranking, start=1):
        if str(item["newid"]) in pertinents:
            trouvees += 1
            rappel = trouvees / len(pertinents) if pertinents else 0.0
            precision = trouvees / rang
            precisions.append((rappel, precision))
    for r in niveau:
        eligible = [precision for rappel, precision in precisions if rappel >= r]
        resultat.append(max(eligible) if eligible else 0.0)
    return resultat


def evaluer_requete(ranking, pertinents):
    precision10, rappel10, f10 = precision_recall(ranking, pertinents, 10)
    precision20, rappel20, f20 = precision_recall(ranking, pertinents, 20)
    return {
        "precision": precision10,
        "rappel": rappel10,
        "f_mesure": f10,
        "precision10": precision10,
        "rappel10": rappel10,
        "f_mesure10": f10,
        "precision20": precision20,
        "rappel20": rappel20,
        "f_mesure20": f20,
        "ap": average_precision(ranking, pertinents),
        "p_at_5": precision_at(ranking, pertinents, 5),
        "p_at_10": precision_at(ranking, pertinents, 10),
        "p_at_20": precision_at(ranking, pertinents, 20),
        "r_precision": r_precision(ranking, pertinents),
        "rr": reciprocal_rank(ranking, pertinents),
        "ndcg10": ndcg_at(ranking, pertinents, 10),
        "interpolated": eleven_point_interpolation(ranking, pertinents),
        "pertinent_rank_metrics": precision_rappel_aux_pertinents(
            ranking, pertinents
        ),
    }


def evaluer_configuration(resultats, etapes, qrels, queries,
                          modele="tfidf", matching="cosinus"):
    ranking = {}
    per_query = {}
    for query_id, query_text in queries.items():
        found = recherche.rechercher(
            query_text, resultats, etapes,
            modele=modele, matching=matching, k=None
        )
        ranking[query_id] = found["results"]
        pertinents = qrels.get(query_id, set())
        per_query[query_id] = evaluer_requete(found["results"], pertinents)
    return ranking, per_query


def moyennes(per_query):
    if not per_query:
        return {}
    clefs = [
        "ap", "p_at_5", "p_at_10", "p_at_20",
        "r_precision", "rr", "ndcg10",
    ]
    moyennes = {clef: sum(v[clef] for v in per_query.values()) / len(per_query) for clef in clefs}
    moyennes["map"] = moyennes["ap"]
    moyennes["mrr"] = moyennes["rr"]
    all_precision = [
        per_query[query_id]["interpolated"]
        for query_id in per_query
    ]
    moyennes["interpolated"] = [
        sum(values[i] for values in all_precision) / len(all_precision)
        for i in range(11)
    ]
    return moyennes


def courbe_precision_recall(per_query):
    all_precision = [
        per_query[query_id]["interpolated"]
        for query_id in per_query
    ]
    if not all_precision:
        return [0.0] * 11
    return [
        sum(values[i] for values in all_precision) / len(all_precision)
        for i in range(11)
    ]


def grille_complete():
    return (
        [
            (modele, "cosinus")
            for modele in ("bow", "f", "tf", "tfidf")
        ]
        + [
            (modele, "produit_scalaire")
            for modele in ("bow", "f", "tf", "tfidf")
        ]
        + [
            ("tfidf", methode)
            for methode in (
                "dice", "jaccard", "euclidienne",
            )
        ]
        + [
            ("bow", methode)
            for methode in ("booleen_et", "booleen_ou")
        ]
    )
