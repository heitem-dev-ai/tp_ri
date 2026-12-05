import hashlib
import json
import os
import secrets
from datetime import datetime


def hacher_mot_de_passe(mot_de_passe, sel=None):
    sel = sel or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", mot_de_passe.encode("utf-8"), sel.encode("utf-8"), 200000
    )
    return sel, digest.hex()


def verifier_mot_de_passe(mot_de_passe, sel, digest_attendu):
    _, digest = hacher_mot_de_passe(mot_de_passe, sel)
    return secrets.compare_digest(digest, digest_attendu)


class GestionUtilisateurs:
    def __init__(self, chemin):
        self.chemin = os.path.abspath(chemin)
        dossier = os.path.dirname(self.chemin)
        if dossier and not os.path.isdir(dossier):
            os.makedirs(dossier)
        self._charger()

    def _charger(self):
        if os.path.exists(self.chemin):
            with open(self.chemin, "r", encoding="utf-8") as fichier:
                self.data = json.load(fichier)
        else:
            self.data = {"users": {}}

    def _sauvegarder(self):
        with open(self.chemin, "w", encoding="utf-8") as fichier:
            json.dump(self.data, fichier, indent=2, ensure_ascii=False)

    def inscrire(self, nom, mot_de_passe):
        nom = nom.strip()
        if not nom or not mot_de_passe:
            raise ValueError("Nom et mot de passe obligatoires.")
        if nom in self.data["users"]:
            raise ValueError("Ce nom d'utilisateur existe déjà.")
        sel, digest = hacher_mot_de_passe(mot_de_passe)
        self.data["users"][nom] = {
            "salt": sel,
            "password_hash": digest,
            "history": [],
            "saved_searches": [],
            "profile": {
                "term_weights": {},
                "relevant_docs": [],
                "class_interest": {},
            },
        }
        self._sauvegarder()
        return nom

    def connecter(self, nom, mot_de_passe):
        utilisateur = self.data["users"].get(nom)
        if not utilisateur:
            raise ValueError("Utilisateur inconnu.")
        if not verifier_mot_de_passe(
            mot_de_passe, utilisateur["salt"], utilisateur["password_hash"]
        ):
            raise ValueError("Mot de passe incorrect.")
        return utilisateur

    def obtenir(self, nom):
        return self.data["users"].get(nom)

    def enregistrer_recherche(self, nom, recherche):
        utilisateur = self.obtenir(nom)
        if utilisateur is None:
            raise ValueError("Utilisateur inconnu.")
        recherche = dict(recherche)
        recherche["date"] = recherche.get("date") or datetime.now().isoformat(timespec="seconds")
        utilisateur["history"].append(recherche)

        poids = utilisateur["profile"]["term_weights"]
        for terme in recherche.get("query_terms", []):
            poids[terme] = float(poids.get(terme, 0.0) + 1.0)
        self._sauvegarder()
        return recherche

    def marquer_pertinence(self, nom, newid, pertinent=True):
        utilisateur = self.obtenir(nom)
        if utilisateur is None:
            raise ValueError("Utilisateur inconnu.")
        newid = str(newid)
        relevant_docs = utilisateur["profile"]["relevant_docs"]
        if pertinent and newid not in relevant_docs:
            relevant_docs.append(newid)
            utilisateur["profile"]["class_interest"] = utilisateur["profile"].get(
                "class_interest", {}
            )
        elif not pertinent and newid in relevant_docs:
            relevant_docs.remove(newid)
        self._sauvegarder()

    def sauvegarder_recherche(self, nom, recherche):
        utilisateur = self.obtenir(nom)
        if utilisateur is None:
            raise ValueError("Utilisateur inconnu.")
        copie = dict(recherche)
        copie["saved"] = True
        copie["date_saved"] = datetime.now().isoformat(timespec="seconds")
        utilisateur["saved_searches"].append(copie)
        self._sauvegarder()

    def supprimer_sauvegarde(self, nom, index):
        utilisateur = self.obtenir(nom)
        utilisateur["saved_searches"].pop(index)
        self._sauvegarder()

    def enregistrer_telechargement(self, nom, requete, format_fichier, chemin):
        utilisateur = self.obtenir(nom)
        if utilisateur is None:
            raise ValueError("Utilisateur inconnu.")
        utilisateur["history"].append({
            "date": datetime.now().isoformat(timespec="seconds"),
            "event": "download",
            "query_raw": requete,
            "format": format_fichier,
            "file": os.path.basename(chemin),
        })
        self._sauvegarder()
