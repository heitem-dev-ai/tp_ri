import math
from collections import Counter, defaultdict

import pretraitement


MODELES = {"bow", "f", "tf", "tfidf"}
METHODES = {
    "cosinus", "produit_scalaire", "dice", "jaccard",
    "euclidienne", "booleen_et", "booleen_ou",
}


def _cle_newid(doc_id):
    texte = str(doc_id)
    if texte.isdigit():
        return 0, int(texte)
    return 1, texte


def _idf_du_terme(terme, colonne, resultats):
    idf = resultats.get("idf")
    if isinstance(idf, dict) and terme in idf:
        return float(idf[terme])

    matrice_tfidf = resultats["tfidf"]["matrice_terme_doc"]
    matrice_tf = resultats["tf"]["matrice_terme_doc"]
    ids_docs = resultats["ids_docs"]
    for ligne in range(len(ids_docs)):
        poids_tf = float(matrice_tf[ligne][colonne])
        if poids_tf:
            return float(matrice_tfidf[ligne][colonne]) / poids_tf
    return 0.0


def rechercher(requete, resultats, etapes, modele="tfidf", matching="cosinus", k=10):
    """Classe les documents contenant au moins un terme de la requête."""
    modele = modele.lower()
    matching = matching.lower()
    if modele not in MODELES:
        raise ValueError(f"Modèle inconnu : {modele}")
    if matching not in METHODES:
        raise ValueError(f"Méthode de matching inconnue : {matching}")
    if matching in ("booleen_et", "booleen_ou") and modele != "bow":
        raise ValueError("Le modèle booléen utilise uniquement BoW.")
    if k is not None and k <= 0:
        raise ValueError("K doit être un entier positif.")

    tokens = pretraitement.appliquer_pipeline(requete, etapes)
    frequences = Counter(tokens)
    vocabulaire = resultats["vocabulaire"]
    index_vocabulaire = {terme: i for i, terme in enumerate(vocabulaire)}
    termes_inconnus = [terme for terme in frequences if terme not in index_vocabulaire]
    frequences_connues = {
        terme: frequence
        for terme, frequence in frequences.items()
        if terme in index_vocabulaire
    }

    if not frequences_connues:
        return {
            "results": [],
            "query_terms": list(frequences),
            "unknown_terms": termes_inconnus,
        }

    max_frequence = max(frequences_connues.values())
    poids_requete = {}
    for terme, frequence in frequences_connues.items():
        if modele == "bow":
            poids = 1.0
        elif modele == "f":
            poids = float(frequence)
        else:
            poids = frequence / max_frequence
            if modele == "tfidf":
                poids *= _idf_du_terme(
                    terme, index_vocabulaire[terme], resultats
                )
        if poids:
            poids_requete[terme] = float(poids)

    index_modele = resultats[modele]
    liste_inversee = index_modele["liste_inversee"]
    produits = defaultdict(float)
    candidats = set()
    for terme, poids_q in poids_requete.items():
        for doc_id, poids_doc in liste_inversee.get(terme, ()):
            candidats.add(doc_id)
            produits[doc_id] += poids_q * float(poids_doc)

    if matching in ("booleen_et", "booleen_ou"):
        ensembles = []
        for terme in poids_requete:
            ensembles.append({
                doc_id for doc_id, _poids in liste_inversee.get(terme, ())
            })
        if matching == "booleen_et":
            candidats = set.intersection(*ensembles) if ensembles else set()
        else:
            candidats = set.union(*ensembles) if ensembles else set()
        scores = [
            {"newid": doc_id, "score": 1.0}
            for doc_id in candidats
        ]
        scores.sort(key=lambda resultat: _cle_newid(resultat["newid"]))
        return {
            "results": scores if k is None else scores[:k],
            "query_terms": list(frequences),
            "unknown_terms": termes_inconnus,
        }

    ids_docs = resultats["ids_docs"]
    lignes_docs = {doc_id: i for i, doc_id in enumerate(ids_docs)}
    matrice = index_modele["matrice_terme_doc"]
    norme_requete = math.sqrt(
        sum(poids * poids for poids in poids_requete.values())
    )

    scores = []
    for doc_id in candidats:
        produit_scalaire = produits[doc_id]
        if matching == "cosinus":
            norme_document = float(
                index_modele.get("normes_documents", {}).get(
                    str(doc_id), 0.0
                )
            )
            if not norme_document:
                ligne = lignes_docs[doc_id]
                norme_document = math.sqrt(
                    sum(float(poids) ** 2 for poids in matrice[ligne])
                )
            if norme_document == 0 or norme_requete == 0:
                continue
            score = produit_scalaire / (norme_document * norme_requete)
        elif matching == "produit_scalaire":
            score = produit_scalaire
        elif matching in ("dice", "jaccard", "euclidienne"):
            norme_document_carre = float(
                index_modele.get("normes_documents", {}).get(
                    str(doc_id), 0.0
                ) ** 2
            )
            if not norme_document_carre:
                ligne = lignes_docs[doc_id]
                norme_document_carre = sum(
                    float(poids) ** 2 for poids in matrice[ligne]
                )
            norme_requete_carre = sum(
                poids * poids for poids in poids_requete.values()
            )
            if matching == "dice":
                denominateur = norme_document_carre + norme_requete_carre
                score = (
                    2 * produit_scalaire / denominateur
                    if denominateur else 0.0
                )
            elif matching == "jaccard":
                denominateur = norme_document_carre + norme_requete_carre - produit_scalaire
                score = (
                    produit_scalaire / denominateur
                    if denominateur else 0.0
                )
            else:
                norme_document_carre = float(
                    index_modele.get("normes_documents", {}).get(
                        str(doc_id), 0.0
                    ) ** 2
                )
                if not norme_document_carre:
                    ligne = lignes_docs[doc_id]
                    norme_document_carre = sum(
                        float(poids) ** 2 for poids in matrice[ligne]
                    )
                distance_carre = (
                    norme_document_carre
                    + norme_requete_carre
                    - 2 * produit_scalaire
                )
                score = math.sqrt(max(0.0, distance_carre))
        if matching != "euclidienne" and score > 0:
            scores.append({"newid": doc_id, "score": float(score)})

    if matching == "euclidienne":
        scores = []
        for doc_id in candidats:
            norme_document_carre = float(
                index_modele.get("normes_documents", {}).get(
                    str(doc_id), 0.0
                ) ** 2
            )
            if not norme_document_carre:
                ligne = lignes_docs[doc_id]
                norme_document_carre = sum(
                    float(poids) ** 2 for poids in matrice[ligne]
                )
            distance_carre = (
                norme_document_carre
                + norme_requete_carre
                - 2 * produits[doc_id]
            )
            scores.append({
                "newid": doc_id,
                "score": math.sqrt(max(0.0, distance_carre)),
            })

    if matching == "euclidienne":
        scores.sort(key=lambda resultat: (
            resultat["score"],
            _cle_newid(resultat["newid"]),
        ))
    else:
        scores.sort(key=lambda resultat: (
            -resultat["score"],
            _cle_newid(resultat["newid"]),
        ))
    return {
        "results": scores if k is None else scores[:k],
        "query_terms": list(frequences),
        "unknown_terms": termes_inconnus,
    }
