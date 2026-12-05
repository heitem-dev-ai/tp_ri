import os
import subprocess


DOSSIER = os.path.dirname(os.path.abspath(__file__))
TREC_EVAL = os.path.join(
    DOSSIER,
    "trec_eval_source",
    "trec_eval-9.0.8",
    "trec_eval.exe",
)
QRELS = os.path.join(DOSSIER, "experiences_phase2", "qrels.txt")
RUN = os.path.join(
    DOSSIER,
    "experiences_phase2",
    "trec",
    "Q-desc_tfidf_cosinus.txt",
)
SORTIE = os.path.join(
    DOSSIER,
    "experiences_phase2",
    "verification_trec_eval.txt",
)


def verifier():
    if not os.path.exists(TREC_EVAL):
        raise FileNotFoundError(
            "Compilez trec_eval.exe dans trec_eval_source/trec_eval-9.0.8 "
            "ou installez pytrec_eval."
        )
    if not os.path.exists(QRELS) or not os.path.exists(RUN):
        raise FileNotFoundError(
            "Générez d'abord qrels.txt et le run TREC avec experiences_phase2.py."
        )
    processus = subprocess.run(
        [
            TREC_EVAL,
            "-m", "map",
            "-m", "P.10",
            "-m", "Rprec",
            "-m", "recip_rank",
            "-m", "ndcg_cut.10",
            QRELS,
            RUN,
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    with open(SORTIE, "w", encoding="utf-8") as fichier:
        fichier.write(processus.stdout)
    return processus.stdout


if __name__ == "__main__":
    print(verifier())
