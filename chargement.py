import csv
import json
import os
import re


CLASSES_REUTERS = (
    "earn", "acq", "money-fx", "grain", "crude",
    "trade", "interest", "ship", "wheat", "corn",
)


def _liste_fichiers_sgm(dossier):
    if not os.path.isdir(dossier):
        raise FileNotFoundError(f"Dossier introuvable : {dossier}")

    fichiers = sorted(
        os.path.join(dossier, nom)
        for nom in os.listdir(dossier)
        if nom.lower().endswith(".sgm")
    )
    return fichiers


def charger_corpus_reuters(dossier, nb_max=1000, classes_voulues=None):
    """Charge des dépêches Reuters classées et renvoie textes et classes par NEWID."""
    if nb_max <= 0:
        raise ValueError("Le nombre maximum de documents doit être positif.")

    classes_cibles = set(
        CLASSES_REUTERS if classes_voulues is None else classes_voulues
    )
    if not classes_cibles:
        raise ValueError("Il faut sélectionner au moins une classe Reuters.")
    classes_cibles = {classe.lower() for classe in classes_cibles}

    documents = {}
    classes_documents = {}

    for chemin in _liste_fichiers_sgm(dossier):
        with open(chemin, "r", encoding="latin-1") as fichier:
            contenu = fichier.read()

        for bloc in contenu.split("</REUTERS>"):
            if len(documents) >= nb_max:
                return documents, classes_documents

            match_id = re.search(r'NEWID="(\d+)"', bloc, flags=re.IGNORECASE)
            match_topics = re.search(
                r"<TOPICS\b[^>]*>(.*?)</TOPICS>",
                bloc,
                flags=re.DOTALL | re.IGNORECASE,
            )
            if not match_id or not match_topics:
                continue

            classes = [
                classe.strip().lower()
                for classe in re.findall(
                    r"<D>\s*(.*?)\s*</D>",
                    match_topics.group(1),
                    flags=re.DOTALL | re.IGNORECASE,
                )
                if classe.strip()
            ]
            if not classes or not classes_cibles.intersection(classes):
                continue

            match_titre = re.search(
                r"<TITLE>(.*?)</TITLE>", bloc, flags=re.DOTALL | re.IGNORECASE
            )
            match_corps = re.search(
                r"<BODY>(.*?)</BODY>", bloc, flags=re.DOTALL | re.IGNORECASE
            )
            titre = match_titre.group(1).strip() if match_titre else ""
            corps = match_corps.group(1).strip() if match_corps else ""
            texte = (titre + " " + corps).strip()
            if not texte:
                continue

            doc_id = match_id.group(1)
            documents[doc_id] = texte
            classes_documents[doc_id] = classes

    return documents, classes_documents


def exporter_classes_json(classes_documents, chemin):
    """Exporte les classes retenues sous la forme NEWID/classes."""
    donnees = [
        {"newid": doc_id, "classes": classes}
        for doc_id, classes in classes_documents.items()
    ]
    with open(chemin, "w", encoding="utf-8") as fichier:
        json.dump(donnees, fichier, indent=2, ensure_ascii=False)
    return chemin


def charger_documents(dossier, nb_max=500):
    """Lit un corpus Reuters et renvoie {id_doc: texte}.
    - limite le nombre de documents chargés ;
    - extrait NEWID, TITLE et BODY ;
    - ignore les blocs sans texte utile.
    """
    if nb_max <= 0:
        raise ValueError("Le nombre maximum de documents doit être positif.")

    documents = {}

    for chemin in _liste_fichiers_sgm(dossier):
        with open(chemin, "r", encoding="latin-1") as fichier:
            contenu = fichier.read()

        blocs = contenu.split("</REUTERS>")

        for bloc in blocs:
            if len(documents) >= nb_max:
                return documents

            match_id = re.search(r'NEWID="(\d+)"', bloc)
            if not match_id:
                continue

            doc_id = match_id.group(1)
            match_titre = re.search(
                r"<TITLE>(.*?)</TITLE>", bloc, flags=re.DOTALL | re.IGNORECASE
            )
            titre = match_titre.group(1).strip() if match_titre else ""

            match_corps = re.search(
                r"<BODY>(.*?)</BODY>", bloc, flags=re.DOTALL | re.IGNORECASE
            )
            corps = match_corps.group(1).strip() if match_corps else ""

            texte = (titre + " " + corps).strip()
            if texte:
                documents[doc_id] = texte

    return documents


def charger_csv(chemin, nb_max=500):
    """Lit un CSV Reuters à en-têtes et renvoie {id_doc: texte}."""
    if not os.path.isfile(chemin):
        raise FileNotFoundError(f"Fichier CSV introuvable : {chemin}")
    if nb_max <= 0:
        raise ValueError("Le nombre maximum de documents doit être positif.")

    with open(chemin, "r", encoding="utf-8-sig", newline="") as fichier:
        echantillon = fichier.read(4096)
        fichier.seek(0)
        try:
            dialecte = csv.Sniffer().sniff(echantillon, delimiters=",;\t")
        except csv.Error:
            dialecte = csv.excel

        lecteur = csv.DictReader(fichier, dialect=dialecte)
        if not lecteur.fieldnames:
            raise ValueError("Le CSV doit contenir une ligne d'en-têtes.")

        colonnes = {
            re.sub(r"[^a-z0-9]", "", nom.lower()): nom
            for nom in lecteur.fieldnames
            if nom
        }

        def trouver(noms):
            for nom in noms:
                if nom in colonnes:
                    return colonnes[nom]
            return None

        colonne_id = trouver(("newid", "documentid", "docid", "id"))
        colonne_titre = trouver(("title", "headline", "subject"))
        colonne_texte = trouver(
            ("text", "body", "content", "article", "articletext", "description")
        )

        if not colonne_titre and not colonne_texte:
            raise ValueError(
                "Colonnes de texte non reconnues. Le CSV doit contenir un titre, "
                "un texte, un corps ou un contenu d'article."
            )

        documents = {}
        for numero, ligne in enumerate(lecteur, start=1):
            if len(documents) >= nb_max:
                break

            titre = (ligne.get(colonne_titre) or "").strip() if colonne_titre else ""
            texte = (ligne.get(colonne_texte) or "").strip() if colonne_texte else ""
            contenu = (titre + " " + texte).strip()
            if not contenu:
                continue

            doc_id = (ligne.get(colonne_id) or "").strip() if colonne_id else ""
            if not doc_id:
                doc_id = str(numero)
            if doc_id in documents:
                doc_id = f"{doc_id}_{numero}"
            documents[doc_id] = contenu

    return documents
