import json
import math
import os
import tempfile
import unittest

import chargement
import indexation
import pretraitement
import recherche
import evaluation
import utilisateurs


class TestPreparationCorpus(unittest.TestCase):
    def test_charge_documents_classes_depuis_reuters(self):
        dossier = os.path.join(os.path.dirname(__file__), "..", "test_docs")
        documents, classes = chargement.charger_corpus_reuters(
            dossier, nb_max=1, classes_voulues=["earn"]
        )

        self.assertEqual(list(documents), ["1"])
        self.assertEqual(classes["1"], ["earn"])
        self.assertIn("COCOA", documents["1"])

    def test_preserve_classes_multiples_et_exclut_autres_classes(self):
        contenu = (
            '<REUTERS NEWID="7"><TOPICS><D>earn</D><D>acq</D></TOPICS>'
            "<TITLE>Company deal</TITLE><BODY>Market news</BODY></REUTERS>"
            '<REUTERS NEWID="8"><TOPICS><D>ship</D></TOPICS>'
            "<BODY>Shipping news</BODY></REUTERS>"
        )
        with tempfile.TemporaryDirectory() as dossier:
            chemin = os.path.join(dossier, "sample.sgm")
            with open(chemin, "w", encoding="latin-1") as fichier:
                fichier.write(contenu)

            documents, classes = chargement.charger_corpus_reuters(
                dossier, nb_max=10, classes_voulues=["earn"]
            )

        self.assertEqual(list(documents), ["7"])
        self.assertEqual(classes["7"], ["earn", "acq"])

    def test_exporte_classes_json(self):
        with tempfile.TemporaryDirectory() as dossier:
            chemin = os.path.join(dossier, "classes.json")
            chargement.exporter_classes_json({"42": ["earn", "acq"]}, chemin)

            with open(chemin, "r", encoding="utf-8") as fichier:
                contenu = json.load(fichier)

        self.assertEqual(
            contenu, [{"newid": "42", "classes": ["earn", "acq"]}]
        )


class TestRechercheJour1(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index = indexation.construire_index(
            {
                "10": ["oil", "price"],
                "2": ["oil"],
                "3": ["grain"],
            },
            ["10", "2", "3"],
        )

    def test_idf_est_logarithme_base_deux(self):
        self.assertAlmostEqual(self.index["idf"]["oil"], math.log2(3 / 2))

    def test_cosinus_classe_et_departage_newid(self):
        resultat = recherche.rechercher(
            "oil price", self.index, [], modele="bow", matching="cosinus", k=10
        )

        self.assertEqual([item["newid"] for item in resultat["results"]], ["10", "2"])
        self.assertAlmostEqual(resultat["results"][0]["score"], 1.0)
        self.assertAlmostEqual(resultat["results"][1]["score"], 2 ** -0.5)

    def test_produit_scalaire_signale_termes_absents(self):
        resultat = recherche.rechercher(
            "oil oil missing",
            self.index,
            [],
            modele="f",
            matching="produit_scalaire",
            k=10,
        )

        self.assertEqual(resultat["unknown_terms"], ["missing"])
        self.assertEqual([item["newid"] for item in resultat["results"]], ["2", "10"])
        self.assertEqual(
            [item["score"] for item in resultat["results"]], [2.0, 2.0]
        )

    def test_tfidf_accepte_un_ancien_index_sans_champ_idf(self):
        index_ancien = dict(self.index)
        index_ancien.pop("idf")
        resultat = recherche.rechercher(
            "oil", index_ancien, [], modele="tfidf", matching="cosinus", k=10
        )

        self.assertEqual([item["newid"] for item in resultat["results"]], ["2", "10"])


class TestValidationSujet(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        etapes = ["tag_cleaning", "normalisation", "stopwords", "stemming"]
        cls.etapes = etapes
        texts = {
            "d1": "<TITLE>Oil prices rise</TITLE><BODY>Oil prices rose as OPEC cut its output.</BODY>",
            "d2": "<BODY>OPEC meets; oil output is steady.</BODY>",
            "d3": "<BODY>Wheat prices fall.</BODY>",
        }
        docs_tokens = {
            newid: pretraitement.appliquer_pipeline(text, etapes)
            for newid, text in texts.items()
        }
        cls.index = indexation.construire_index(docs_tokens, list(texts))

    def test_pipeline_opec_oil_prices(self):
        query = pretraitement.appliquer_pipeline(
            "OPEC oil prices", self.etapes
        )
        self.assertEqual(query, ["opec", "oil", "price"])

    def test_cosinus_mini_corpus(self):
        found = recherche.rechercher(
            "OPEC oil prices", self.index, self.etapes,
            modele="bow", matching="cosinus", k=10,
        )
        scores = {item["newid"]: item["score"] for item in found["results"]}
        self.assertAlmostEqual(scores["d1"], 0.6546537, places=4)
        self.assertAlmostEqual(scores["d2"], 0.5163978, places=4)
        self.assertAlmostEqual(scores["d3"], 0.3333333, places=4)

    def test_dice_jaccard_euclidienne_tfidf(self):
        expected = {
            "dice": {"d1": 0.4543, "d2": 0.1934, "d3": 0.1070},
            "jaccard": {"d1": 0.2939, "d2": 0.1070, "d3": 0.0566},
            "euclidienne": {"d1": 1.4336, "d2": 2.3893, "d3": 2.3893},
        }
        for matching, values in expected.items():
            found = recherche.rechercher(
                "OPEC oil prices", self.index, self.etapes,
                modele="tfidf", matching=matching, k=None,
            )
            scores = {item["newid"]: item["score"] for item in found["results"]}
            for newid, expected_score in values.items():
                if matching == "euclidienne":
                    self.assertAlmostEqual(scores[newid], expected_score, places=3)
                else:
                    self.assertAlmostEqual(scores[newid], expected_score, places=3)

    def test_euclidienne_trie_par_distance_croissante(self):
        found = recherche.rechercher(
            "OPEC oil prices", self.index, self.etapes,
            modele="tfidf", matching="euclidienne", k=None,
        )
        distances = [
            (item["newid"], item["score"])
            for item in found["results"]
        ]
        distances.sort(key=lambda item: item[1])
        self.assertEqual(
            [newid for newid, _score in distances],
            [item["newid"] for item in found["results"]],
        )

    def test_mesures_td3(self):
        s1 = ["R", "N", "N", "R", "N", "N", "N", "N", "R", "R"]
        s2 = ["N", "R", "N", "N", "R", "R", "R", "N", "N", "N"]
        pertinents = {"1", "4", "9", "10"}
        r1 = [{"newid": str(i)} for i in range(1, 11)]
        r2 = [{"newid": str(i)} for i in range(1, 11)]
        p1 = {"1": True, "4": True, "9": True, "10": True}
        p2 = {"2": True, "5": True, "6": True, "7": True}
        self.assertAlmostEqual(evaluation.average_precision(
            r1, set(p1)
        ), 0.5583333, places=4)
        self.assertAlmostEqual(evaluation.r_precision(
            r1, set(p1)
        ), 0.5, places=4)
        self.assertAlmostEqual(evaluation.average_precision(
            r2, set(p2)
        ), 0.4928571, places=4)
        self.assertAlmostEqual(evaluation.r_precision(
            r2, set(p2)
        ), 0.25, places=4)

    def test_precision_rappel_a_chaque_pertinent(self):
        ranking = [{"newid": str(i)} for i in range(1, 5)]
        mesures = evaluation.precision_rappel_aux_pertinents(
            ranking, {"1", "3"}
        )
        self.assertEqual(mesures[0]["rang"], 1)
        self.assertAlmostEqual(mesures[0]["precision"], 1.0)
        self.assertAlmostEqual(mesures[0]["rappel"], 0.5)
        self.assertEqual(mesures[1]["rang"], 3)
        self.assertAlmostEqual(mesures[1]["precision"], 2 / 3)
        self.assertAlmostEqual(mesures[1]["rappel"], 1.0)


class TestUtilisateur(unittest.TestCase):
    def test_inscription_connexion_sans_mot_de_passe_en_clair(self):
        with tempfile.TemporaryDirectory() as dossier:
            gestion = utilisateurs.GestionUtilisateurs(
                os.path.join(dossier, "utilisateurs.json")
            )
            gestion.inscrire("etudiant42", "secret")
            utilisateur = gestion.connecter("etudiant42", "secret")
            with open(gestion.chemin, "r", encoding="utf-8") as fichier:
                stockage_json = fichier.read()

        self.assertIn("password_hash", utilisateur)
        self.assertNotIn("secret", stockage_json)


if __name__ == "__main__":
    unittest.main()
