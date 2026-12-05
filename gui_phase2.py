import csv
import json
import os
import time
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

import chargement
import evaluation
import pretraitement
import recherche
import stockage
import utilisateurs


QUERIES = {
    "earn": "corporate profits earnings",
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


class ApplicationPhase2:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Moteur de Recherche RI - Phase 2")
        self.root.geometry("1120x820")

        self.resultats = None
        self.etapes = ["tag_cleaning", "normalisation", "stopwords", "stemming"]
        self.documents = {}
        self.classes_documents = {}
        self.current_results = []
        self.current_query = ""
        self.current_params = {}
        self.user = None
        self.max_termes_requete = 30
        self.comportement_longueur = "troncature"
        self.modele_publie = "tfidf"
        self.matching_publie = "cosinus"
        self.k_publie = "10"

        dossier_data = os.path.join(os.path.dirname(__file__), "data")
        os.makedirs(dossier_data, exist_ok=True)
        self.users = utilisateurs.GestionUtilisateurs(
            os.path.join(dossier_data, "utilisateurs.json")
        )
        chemin_publication = os.path.join(os.path.dirname(__file__), "publication.json")
        if os.path.exists(chemin_publication):
            try:
                with open(chemin_publication, "r", encoding="utf-8") as fichier:
                    publication = json.load(fichier)
                recherche_config = publication.get("recherche", {})
                if recherche_config:
                    self.max_termes_requete = int(
                        recherche_config.get("taille_max_requete", 30)
                    )
                    self.comportement_longueur = recherche_config.get(
                        "comportement_longueur", "troncature"
                    )
                    if "pipeline" in publication:
                        self.etapes = publication["pipeline"]
                    self.modele_publie = recherche_config.get("modele", "tfidf")
                    self.matching_publie = recherche_config.get(
                        "matching", "cosinus"
                    )
                    self.k_publie = str(recherche_config.get("K", 10))
            except (OSError, ValueError, json.JSONDecodeError):
                pass

        notebook = ttk.Notebook(self.root)
        notebook.pack(fill="both", expand=True)
        self.page_recherche = ttk.Frame(notebook)
        self.page_compte = ttk.Frame(notebook)
        self.page_evaluation = ttk.Frame(notebook)
        notebook.add(self.page_recherche, text="Recherche")
        notebook.add(self.page_compte, text="Compte et historique")
        notebook.add(self.page_evaluation, text="Évaluation")
        self.creer_recherche()
        self.creer_compte()
        self.creer_evaluation()

    def charger_index(self):
        dossier = filedialog.askdirectory(
            title="Sélectionner le dossier contenant index.pkl et config.json",
            initialdir=os.path.dirname(__file__),
        )
        if not dossier:
            return
        try:
            self.resultats, config = stockage.charger_index(dossier)
            self.etapes = config.get("etapes", self.etapes)
            if os.path.exists(os.path.join(dossier, "documents.json")):
                with open(os.path.join(dossier, "documents.json"), "r", encoding="utf-8") as fichier:
                    self.documents = json.load(fichier)
            if os.path.exists(os.path.join(dossier, "classes.json")):
                with open(os.path.join(dossier, "classes.json"), "r", encoding="utf-8") as fichier:
                    valeurs = json.load(fichier)
                self.classes_documents = {
                    str(item["newid"]): item["classes"] for item in valeurs
                } if isinstance(valeurs, list) else valeurs
            self.label_index.config(
                text=f"{len(self.resultats['ids_docs'])} documents - vocabulaire "
                     f"{len(self.resultats['vocabulaire'])}"
            )
            messagebox.showinfo("Index chargé", "Index et pipeline chargés.")
        except (OSError, ValueError, KeyError) as erreur:
            messagebox.showerror("Erreur", str(erreur))

    def creer_recherche(self):
        haut = ttk.LabelFrame(self.page_recherche, text="Configuration")
        haut.pack(fill="x", padx=10, pady=8)

        ttk.Button(haut, text="Charger un index", command=self.charger_index).pack(side="left", padx=5, pady=5)
        self.label_index = ttk.Label(haut, text="Aucun index chargé")
        self.label_index.pack(side="left", padx=10)

        ttk.Label(haut, text="Modèle :").pack(side="left", padx=(15, 4))
        self.modele = ttk.Combobox(
            haut, state="readonly", width=9,
            values=("bow", "f", "tf", "tfidf"),
        )
        self.modele.set(self.modele_publie)
        self.modele.pack(side="left")

        ttk.Label(haut, text="Matching :").pack(side="left", padx=(15, 4))
        self.matching = ttk.Combobox(
            haut, state="readonly", width=18,
            values=(
                "cosinus", "produit_scalaire", "dice", "jaccard",
                "euclidienne", "booleen_et", "booleen_ou",
            ),
        )
        self.matching.set(self.matching_publie)
        self.matching.pack(side="left")

        ttk.Label(haut, text="K :").pack(side="left", padx=(15, 4))
        self.k = ttk.Combobox(haut, width=7, values=("5", "10", "20", "50"))
        self.k.set(self.k_publie)
        self.k.pack(side="left")

        ligne = ttk.Frame(self.page_recherche)
        ligne.pack(fill="x", padx=10, pady=5)
        ttk.Label(ligne, text="Requête :").pack(side="left")
        self.entry_requete = ttk.Entry(ligne)
        self.entry_requete.pack(side="left", fill="x", expand=True, padx=5)
        ttk.Button(ligne, text="Lancer", command=self.effectuer_recherche).pack(side="left", padx=5)

        presets = ttk.Frame(self.page_recherche)
        presets.pack(fill="x", padx=10, pady=4)
        ttk.Label(presets, text="Requête de test :").pack(side="left")
        self.query_test = ttk.Combobox(
            presets, state="readonly", values=tuple(QUERIES),
            width=20,
        )
        self.query_test.set("crude")
        self.query_test.pack(side="left", padx=5)
        ttk.Button(presets, text="Q-nom", command=lambda: self.effectuer_recherche(True, False)).pack(side="left")
        ttk.Button(presets, text="Q-desc", command=lambda: self.effectuer_recherche(False, True)).pack(side="left")

        self.label_recherche = ttk.Label(self.page_recherche, text="")
        self.label_recherche.pack(anchor="w", padx=10)

        colonnes = ("rang", "newid", "titre", "score", "classes")
        self.table = ttk.Treeview(self.page_recherche, columns=colonnes, show="headings", height=16)
        for colonne, texte in zip(colonnes, ("Rang", "NEWID", "Titre", "Score", "Classes")):
            self.table.heading(colonne, text=texte)
        self.table.column("rang", width=60, anchor="center")
        self.table.column("newid", width=90, anchor="center")
        self.table.column("titre", width=480)
        self.table.column("score", width=100, anchor="center")
        self.table.column("classes", width=180)
        self.table.pack(fill="both", expand=True, padx=10, pady=5)

        self.zone_extrait = tk.Text(self.page_recherche, height=5, wrap="word")
        self.zone_extrait.pack(fill="x", padx=10, pady=(0, 5))
        self.zone_extrait.tag_configure("terme", background="#FFF3CD")
        self.table.bind("<<TreeviewSelect>>", self.afficher_extrait)

        actions = ttk.Frame(self.page_recherche)
        actions.pack(fill="x", padx=10, pady=5)
        ttk.Button(actions, text="Marquer pertinent", command=self.marquer).pack(side="left")
        ttk.Button(actions, text="Sauvegarder", command=self.sauvegarder_recherche).pack(side="left", padx=5)
        ttk.Button(actions, text="Exporter CSV", command=lambda: self.exporter("csv")).pack(side="left", padx=5)
        ttk.Button(actions, text="Exporter JSON", command=lambda: self.exporter("json")).pack(side="left")

    def effectuer_recherche(self, nom=False, desc=False):
        if not self.resultats:
            messagebox.showwarning("Recherche", "Chargez d'abord un index.")
            return
        classe = self.query_test.get()
        if nom:
            requete = classe
        elif desc:
            requete = QUERIES[classe]
        else:
            requete = self.entry_requete.get().strip()
        if not requete:
            return
        try:
            k = int(self.k.get())
        except ValueError:
            messagebox.showerror("Paramètre", "K doit être un entier.")
            return
        max_termes = self.max_termes_requete
        tokens_bruts = pretraitement.appliquer_pipeline(
            requete, self.etapes
        )
        if len(tokens_bruts) > max_termes:
            if self.comportement_longueur == "refus":
                messagebox.showerror(
                    "Requête trop longue",
                    f"Maximum autorisé : {max_termes} termes.",
                )
                return
            requete_tokens = tokens_bruts[:max_termes]
            requete = " ".join(requete_tokens)
            message = f"Requête tronquée à {max_termes} termes."
        else:
            message = ""

        modele_recherche = self.modele.get()
        matching_recherche = self.matching.get()
        if matching_recherche in ("booleen_et", "booleen_ou"):
            modele_recherche = "bow"

        debut = time.perf_counter()
        found = recherche.rechercher(
            requete, self.resultats, self.etapes,
            modele=modele_recherche,
            matching=matching_recherche,
            k=k,
        )
        elapsed = (time.perf_counter() - debut) * 1000
        self.current_results = found["results"]
        self.current_query = requete
        self.current_params = {
            "model": modele_recherche,
            "matching": matching_recherche,
            "K": k,
        }

        pertinents = set()
        if nom or desc:
            pertinents = {
                str(newid) for newid, classes in self.classes_documents.items()
                if classe in classes
            }
        for item in self.table.get_children():
            self.table.delete(item)
        matching = self.matching.get()
        for rang, item in enumerate(self.current_results, start=1):
            newid = str(item["newid"])
            if not pertinents and self.user:
                relevant = str(newid) in self.users.obtenir(self.user)["profile"]["relevant_docs"]
            else:
                relevant = newid in pertinents
            titre = self.documents.get(newid, "")
            titre = " ".join(titre.split()[:18]) if titre else f"Document {newid}"
            classes = ", ".join(self.classes_documents.get(newid, []))
            iid = self.table.insert("", "end", values=(rang, newid, titre, f"{item['score']:.6f}", classes))
            if relevant:
                self.table.tag_configure("relevant", background="#D4EDDA")
                self.table.item(iid, tags=("relevant",))

        p_at_k = (
            sum(str(item["newid"]) in pertinents for item in self.current_results) / k
            if pertinents else 0.0
        )
        inconnu = ", ".join(found["unknown_terms"]) or "aucun"
        self.label_recherche.config(
            text=f"{modele_recherche} / {matching_recherche} / K={k} | "
                 f"{elapsed:.2f} ms | termes absents : {inconnu} | "
                 f"P@{k}={p_at_k:.4f} | {message}"
        )

        if self.user:
            self.users.enregistrer_recherche(self.user, {
                "query_raw": requete,
                "query_terms": found["query_terms"],
                "params": self.current_params,
                "results": [
                    {
                        "rank": rang,
                        "newid": str(item["newid"]),
                        "score": item["score"],
                        "relevant": str(item["newid"]) in pertinents,
                    }
                    for rang, item in enumerate(self.current_results, start=1)
                ],
                "saved": False,
                "downloads": [],
            })
            self.actualiser_compte()

    def selection_newid(self):
        selection = self.table.selection()
        if not selection:
            return None
        return str(self.table.item(selection[0], "values")[1])

    def afficher_extrait(self, _event=None):
        newid = self.selection_newid()
        if not newid:
            return
        texte = self.documents.get(newid, f"Document {newid}")
        termes = set(pretraitement.appliquer_pipeline(
            self.current_query, self.etapes
        ))
        mots = texte.split()
        taille = min(len(mots), 45)
        debut = max(0, 0)
        for index, mot in enumerate(mots):
            mots_normalises = pretraitement.appliquer_pipeline(
                mot, self.etapes
            )
            if mots_normalises and mots_normalises[0] in termes:
                debut = max(0, index - 12)
                break
        extrait = " ".join(mots[debut:debut + taille])
        self.zone_extrait.delete("1.0", "end")
        self.zone_extrait.insert("1.0", extrait)
        for terme in termes:
            start = "1.0"
            while True:
                position = self.zone_extrait.search(
                    r"\b" + terme.replace("\\", "\\\\") + r"\b",
                    start, "end", regexp=True,
                )
                if not position:
                    break
                fin = f"{position}+{len(terme)}c"
                self.zone_extrait.tag_add("terme", position, fin)
                start = fin

    def marquer(self):
        if not self.user:
            messagebox.showwarning("Compte", "Connectez-vous pour marquer une pertinence.")
            return
        newid = self.selection_newid()
        if not newid:
            return
        utilisateur = self.users.obtenir(self.user)
        pertinent = newid not in utilisateur["profile"]["relevant_docs"]
        self.users.marquer_pertinence(self.user, newid, pertinent)
        if pertinent:
            interests = utilisateur["profile"].get("class_interest", {})
            for classe in self.classes_documents.get(newid, []):
                interests[classe] = float(interests.get(classe, 0.0) + 1.0)
            utilisateur["profile"]["class_interest"] = interests
            self.users._sauvegarder()
        self.actualiser_compte()
        for iid in self.table.get_children():
            if str(self.table.item(iid, "values")[1]) == newid:
                if pertinent:
                    self.table.item(iid, tags=("relevant",))
                else:
                    self.table.item(iid, tags=())

    def sauvegarder_recherche(self):
        if not self.user:
            messagebox.showwarning("Compte", "Connectez-vous pour sauvegarder.")
            return
        if not self.current_results:
            return
        copie = {
            "query_raw": self.current_query,
            "params": self.current_params,
            "results": [
                {"rank": i, "newid": str(item["newid"]), "score": item["score"]}
                for i, item in enumerate(self.current_results, start=1)
            ],
        }
        self.users.sauvegarder_recherche(self.user, copie)
        self.actualiser_compte()
        messagebox.showinfo("Sauvegarde", "Recherche enregistrée.")

    def exporter(self, format_fichier):
        if not self.current_results:
            messagebox.showwarning("Export", "Aucun résultat à exporter.")
            return
        extension = ".csv" if format_fichier == "csv" else ".json"
        chemin = filedialog.asksaveasfilename(
            defaultextension=extension,
            initialfile="resultats_recherche" + extension,
            filetypes=((format_fichier.upper(), "*" + extension),),
        )
        if not chemin:
            return
        lignes = [
            {
                "rank": rang,
                "newid": str(item["newid"]),
                "score": item["score"],
                "titre": self.documents.get(str(item["newid"]), ""),
                "classes": self.classes_documents.get(str(item["newid"]), []),
            }
            for rang, item in enumerate(self.current_results, start=1)
        ]
        if format_fichier == "csv":
            with open(chemin, "w", encoding="utf-8-sig", newline="") as fichier:
                writer = csv.DictWriter(
                    fichier,
                    fieldnames=("rank", "newid", "score", "titre", "classes"),
                )
                writer.writeheader()
                for ligne in lignes:
                    ligne["classes"] = ", ".join(ligne["classes"])
                    writer.writerow(ligne)
        else:
            with open(chemin, "w", encoding="utf-8") as fichier:
                json.dump(lignes, fichier, indent=2, ensure_ascii=False)
        if self.user:
            self.users.enregistrer_telechargement(
                self.user, self.current_query, format_fichier, chemin
            )
            self.actualiser_compte()
        messagebox.showinfo("Export", "Fichier créé.")

    def creer_compte(self):
        cadre = ttk.LabelFrame(self.page_compte, text="Authentification")
        cadre.pack(fill="x", padx=10, pady=8)
        ttk.Label(cadre, text="Utilisateur :").grid(row=0, column=0, padx=5, pady=5)
        self.entry_user = ttk.Entry(cadre, width=20)
        self.entry_user.grid(row=0, column=1)
        ttk.Label(cadre, text="Mot de passe :").grid(row=0, column=2, padx=5)
        self.entry_password = ttk.Entry(cadre, width=20, show="*")
        self.entry_password.grid(row=0, column=3)
        ttk.Button(cadre, text="Connexion", command=self.connecter).grid(row=0, column=4, padx=5)
        ttk.Button(cadre, text="Inscription", command=self.inscrire).grid(row=0, column=5)
        ttk.Button(cadre, text="Déconnexion", command=self.deconnecter).grid(row=0, column=6, padx=5)
        self.label_compte = ttk.Label(cadre, text="Mode invité")
        self.label_compte.grid(row=1, column=0, columnspan=7, sticky="w", padx=5, pady=5)

        colonnes = ("date", "evenement", "requete")
        self.table_historique = ttk.Treeview(
            self.page_compte, columns=colonnes, show="headings", height=12
        )
        for colonne, texte in zip(colonnes, ("Date", "Événement", "Requête")):
            self.table_historique.heading(colonne, text=texte)
        self.table_historique.pack(fill="x", padx=10, pady=8)

        sauvegardes = ttk.LabelFrame(self.page_compte, text="Mes recherches")
        sauvegardes.pack(fill="x", padx=10, pady=5)
        colonnes_s = ("numero", "date", "requete")
        self.table_sauvegardes = ttk.Treeview(
            sauvegardes, columns=colonnes_s, show="headings", height=5
        )
        for colonne, texte in zip(colonnes_s, ("N°", "Date", "Requête")):
            self.table_sauvegardes.heading(colonne, text=texte)
        self.table_sauvegardes.pack(fill="x", padx=5, pady=5)
        boutons_s = ttk.Frame(sauvegardes)
        boutons_s.pack(fill="x", padx=5, pady=5)
        ttk.Button(boutons_s, text="Rouvrir", command=self.rouvrir_sauvegarde).pack(side="left")
        ttk.Button(boutons_s, text="Supprimer", command=self.supprimer_sauvegarde).pack(side="left", padx=5)

        self.zone_profil = tk.Text(self.page_compte, height=12)
        self.zone_profil.pack(fill="both", expand=True, padx=10, pady=(0, 10))

    def inscrire(self):
        try:
            nom = self.users.inscrire(
                self.entry_user.get(), self.entry_password.get()
            )
            messagebox.showinfo("Compte", f"Utilisateur {nom} créé.")
        except ValueError as erreur:
            messagebox.showerror("Compte", str(erreur))

    def connecter(self):
        try:
            nom = self.entry_user.get()
            self.users.connecter(nom, self.entry_password.get())
            self.user = nom
            self.label_compte.config(text=f"Connecté : {nom}")
            self.actualiser_compte()
        except ValueError as erreur:
            messagebox.showerror("Compte", str(erreur))

    def deconnecter(self):
        self.user = None
        self.label_compte.config(text="Mode invité")
        self.actualiser_compte()

    def actualiser_compte(self):
        for iid in self.table_historique.get_children():
            self.table_historique.delete(iid)
        for iid in self.table_sauvegardes.get_children():
            self.table_sauvegardes.delete(iid)
        self.zone_profil.delete("1.0", "end")
        if not self.user:
            self.zone_profil.insert("1.0", "Aucun utilisateur connecté.")
            return
        utilisateur = self.users.obtenir(self.user)
        for evenement in utilisateur["history"]:
            type_evenement = evenement.get("event", "search")
            if type_evenement == "download":
                requete = evenement.get("query_raw", "")
            else:
                requete = evenement.get("query_raw", "")
            self.table_historique.insert(
                "", "end",
                values=(evenement.get("date", ""), type_evenement, requete),
            )
        for index, sauvegarde in enumerate(utilisateur["saved_searches"], start=1):
            self.table_sauvegardes.insert(
                "", "end",
                iid=str(index - 1),
                values=(
                    index,
                    sauvegarde.get("date_saved", ""),
                    sauvegarde.get("query_raw", ""),
                ),
            )
        self.zone_profil.insert(
            "1.0",
            json.dumps(
                {
                    "user": self.user,
                    "history": utilisateur["history"],
                    "saved_searches": utilisateur["saved_searches"],
                    "profile": utilisateur["profile"],
                },
                indent=2,
                ensure_ascii=False,
            ),
        )

    def rouvrir_sauvegarde(self):
        if not self.user:
            messagebox.showwarning("Compte", "Connectez-vous pour rouvrir une recherche.")
            return
        selection = self.table_sauvegardes.selection()
        if not selection:
            return
        index = int(selection[0])
        sauvegarde = self.users.obtenir(self.user)["saved_searches"][index]
        params = sauvegarde.get("params", {})
        self.modele.set(params.get("model", "tfidf"))
        self.matching.set(params.get("matching", "cosinus"))
        self.k.set(str(params.get("K", 10)))
        self.entry_requete.delete(0, "end")
        self.entry_requete.insert(0, sauvegarde.get("query_raw", ""))
        self.current_query = sauvegarde.get("query_raw", "")
        self.current_params = params
        self.current_results = [
            {"newid": item["newid"], "score": item["score"]}
            for item in sauvegarde.get("results", [])
        ]
        messagebox.showinfo("Recherche", "Recherche sauvegardée rouverte.")

    def supprimer_sauvegarde(self):
        if not self.user:
            messagebox.showwarning("Compte", "Connectez-vous pour supprimer une recherche.")
            return
        selection = self.table_sauvegardes.selection()
        if not selection:
            return
        index = int(selection[0])
        self.users.supprimer_sauvegarde(self.user, index)
        self.actualiser_compte()

    def creer_evaluation(self):
        haut = ttk.Frame(self.page_evaluation)
        haut.pack(fill="x", padx=10, pady=8)
        ttk.Button(haut, text="Évaluer la configuration", command=self.evaluer).pack(side="left")
        ttk.Button(haut, text="Exporter résultats TREC", command=self.exporter_trec).pack(side="left", padx=5)
        ttk.Button(haut, text="Générer graphiques", command=self.generer_graphiques).pack(side="left")
        ttk.Button(haut, text="Exporter tableau", command=self.exporter_tableau).pack(side="left", padx=5)

        colonnes = ("requete", "modele", "matching", "map", "p10", "rprec", "mrr", "ndcg10")
        self.table_eval = ttk.Treeview(
            self.page_evaluation, columns=colonnes, show="headings", height=18
        )
        for colonne, texte in zip(colonnes, (
            "Requête", "Modèle", "Matching", "MAP", "P@10", "R-Précision", "MRR", "nDCG@10"
        )):
            self.table_eval.heading(colonne, text=texte)
        self.table_eval.pack(fill="both", expand=True, padx=10, pady=5)

        self.text_eval = tk.Text(self.page_evaluation, height=10)
        self.text_eval.pack(fill="x", padx=10, pady=5)
        self.ranking_cache = {}
        self.summary_cache = {}
        self.per_query_cache = {}

    def evaluer(self):
        if not self.resultats:
            messagebox.showwarning("Évaluation", "Chargez d'abord un index.")
            return
        if not self.classes_documents:
            messagebox.showwarning(
                "Évaluation",
                "Fournissez classes.json à côté de l'index ou chargez un corpus avec les classes.",
            )
            return

        qrels = evaluation.charger_qrels(self.classes_documents)
        queries_nom = {classe: classe for classe in chargement.CLASSES_REUTERS}
        queries_desc = dict(QUERIES)
        for iid in self.table_eval.get_children():
            self.table_eval.delete(iid)
        self.ranking_cache = {}
        self.summary_cache = {}
        self.per_query_cache = {}

        configurations = evaluation.grille_complete()
        configuration_publiee = (
            getattr(self, "modele_publie", "tfidf"),
            getattr(self, "matching_publie", "cosinus"),
        )
        if configuration_publiee not in configurations:
            configurations = [configuration_publiee] + configurations
        for modele, matching in configurations:
            for nom_liste, queries in (
                ("Q-nom", queries_nom),
                ("Q-desc", queries_desc),
            ):
                try:
                    ranking, per_query = evaluation.evaluer_configuration(
                        self.resultats, self.etapes, qrels, queries,
                        modele=modele, matching=matching,
                    )
                except ValueError:
                    continue
                moyennes = evaluation.moyennes(per_query)
                cle = f"{nom_liste}|{modele}|{matching}"
                self.ranking_cache[cle] = ranking
                self.summary_cache[cle] = moyennes
                self.per_query_cache[cle] = per_query
                self.table_eval.insert("", "end", values=(
                    nom_liste, modele, matching,
                    f"{moyennes['map']:.4f}",
                    f"{moyennes['p_at_10']:.4f}",
                    f"{moyennes['r_precision']:.4f}",
                    f"{moyennes['mrr']:.4f}",
                    f"{moyennes['ndcg10']:.4f}",
                ))

        dossier = os.path.join(os.path.dirname(__file__), "data")
        os.makedirs(dossier, exist_ok=True)
        evaluation.exporter_qrels(
            qrels, os.path.join(dossier, "qrels.txt")
        )
        evaluation.exporter_queries(
            {"Q-nom": queries_nom, "Q-desc": queries_desc},
            os.path.join(dossier, "queries.json"),
        )
        self.text_eval.delete("1.0", "end")
        self.text_eval.insert(
            "1.0",
            "Évaluation terminée. Résultats TREC disponibles après l'export."
        )
        messagebox.showinfo("Évaluation", "Évaluation terminée.")

    def exporter_tableau(self):
        if not self.summary_cache:
            messagebox.showwarning("Tableau", "Effectuez d'abord une évaluation.")
            return
        chemin = filedialog.asksaveasfilename(
            title="Exporter le tableau récapitulatif",
            defaultextension=".csv",
            initialfile="tableau_evaluation.csv",
            filetypes=(("CSV", "*.csv"),),
        )
        if not chemin:
            return
        with open(chemin, "w", encoding="utf-8-sig", newline="") as fichier:
            writer = csv.writer(fichier)
            writer.writerow((
                "requete", "modele", "matching", "MAP",
                "P@10", "R-precision", "MRR", "nDCG@10",
            ))
            for cle, summary in self.summary_cache.items():
                parties = cle.split("|")
                if len(parties) == 3:
                    writer.writerow((
                        parties[0], parties[1], parties[2],
                        summary["map"], summary["p_at_10"],
                        summary["r_precision"], summary["mrr"],
                        summary["ndcg10"],
                    ))
        messagebox.showinfo("Tableau", "Tableau évalué exporté.")

    def exporter_trec(self):
        if not self.ranking_cache:
            messagebox.showwarning("TREC", "Effectuez d'abord une évaluation.")
            return
        dossier = filedialog.askdirectory(title="Dossier de résultats TREC")
        if not dossier:
            return
        for cle, ranking in self.ranking_cache.items():
            nom = cle.replace("|", "_").replace("/", "_")
            evaluation.exporter_run(ranking, nom, os.path.join(dossier, nom + ".txt"))
        messagebox.showinfo("TREC", f"Fichiers TREC créés dans :\n{dossier}")

    def generer_graphiques(self):
        if not self.ranking_cache:
            messagebox.showwarning("Graphiques", "Effectuez d'abord une évaluation.")
            return
        try:
            import matplotlib.pyplot as plt
        except ImportError:
            messagebox.showerror("Graphiques", "Matplotlib n'est pas installé.")
            return
        dossier = filedialog.askdirectory(title="Dossier des graphiques")
        if not dossier:
            return
        for cle, summary in self.summary_cache.items():
            points = summary["interpolated"]
            rappel = [i / 10 for i in range(11)]
            plt.figure()
            plt.plot(rappel, points, marker="o")
            plt.xlabel("Rappel")
            plt.ylabel("Précision interpolée")
            plt.title(cle)
            plt.grid(True)
            chemin = os.path.join(dossier, cle.replace("|", "_") + "_precision_rappel.png")
            plt.savefig(chemin, dpi=150, bbox_inches="tight")
            plt.close()

            if cle in self.per_query_cache:
                requetes = list(self.per_query_cache[cle])
                valeurs_ap = [
                    self.per_query_cache[cle][query]["ap"]
                    for query in requetes
                ]
                plt.figure(figsize=(10, 5))
                plt.bar(requetes, valeurs_ap)
                plt.xticks(rotation=45)
                plt.ylabel("AP")
                plt.title("AP par requête - " + cle)
                plt.tight_layout()
                plt.savefig(
                    os.path.join(dossier, cle.replace("|", "_") + "_AP_requetes.png"),
                    dpi=150,
                    bbox_inches="tight",
                )
                plt.close()

        if "Q-desc|tfidf|cosinus" in self.summary_cache:
            clef = "Q-desc|tfidf|cosinus"
        elif "Q-nom|tfidf|cosinus" in self.summary_cache:
            clef = "Q-nom|tfidf|cosinus"
        else:
            clef = next(iter(self.summary_cache), None)
        if clef:
            rankings = self.ranking_cache.get(clef, {})
            qrels = evaluation.charger_qrels(self.classes_documents)
            k_values = list(range(1, 51))
            p_values = []
            for k in k_values:
                precisions = []
                for query_id, ranking in rankings.items():
                    pertinents = qrels.get(query_id, set())
                    precisions.append(
                        evaluation.precision_at(ranking, pertinents, k)
                    )
                p_values.append(
                    sum(precisions) / len(precisions) if precisions else 0.0
                )
            plt.figure()
            plt.plot(k_values, p_values, marker="")
            plt.xlabel("k")
            plt.ylabel("P@k moyen")
            plt.title("Courbe P@k")
            plt.grid(True)
            plt.savefig(
                os.path.join(dossier, "courbe_P_at_k.png"),
                dpi=150,
                bbox_inches="tight",
            )
            plt.close()
        messagebox.showinfo("Graphiques", f"Courbes enregistrées dans :\n{dossier}")

    def demarrer(self):
        self.root.mainloop()


if __name__ == "__main__":
    ApplicationPhase2().demarrer()
