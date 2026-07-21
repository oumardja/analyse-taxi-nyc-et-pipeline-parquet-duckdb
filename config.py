"""
config.py — Configuration centrale du projet taxi NYC (version multi-années).

>>> LIGNES À AJUSTER : ANNEE_DEBUT et ANNEE_FIN <<<

Le projet télécharge PLUSIEURS ANNÉES de données réelles de taxis jaunes de
New York (TLC), pour constituer un volume qui DÉPASSE la mémoire vive d'un PC
ordinaire (16 Go) une fois décompressé. On démontre alors que DuckDB analyse
ce volume sans le charger entièrement, là où pandas échouerait.

Ordre de grandeur :
  - 1 mois  ≈ 50 Mo sur disque, ≈ 1,5 Go en RAM si chargé par pandas
  - 3 ans (36 fichiers) ≈ 1,8 Go sur disque, ≈ 50 Go en RAM si tout chargé
    -> impossible à charger d'un coup sur 16 Go : c'est tout l'intérêt.
"""
from pathlib import Path

# ==========================================================================
#  >>> Plage d'années à télécharger et analyser <<<
#  3 ans suffisent largement à dépasser 16 Go de RAM en cas de chargement.
#  Réduis la plage si tu veux moins de téléchargement (mais >= 1 an pour
#  garder l'effet de dépassement mémoire).
# ==========================================================================
ANNEE_DEBUT = 2021
ANNEE_FIN = 2023
# ==========================================================================

DOSSIER_PROJET = Path(__file__).resolve().parent
DOSSIER_DONNEES = DOSSIER_PROJET / "data"

URL_BASE = "https://d37ci6vzurychx.cloudfront.net/trip-data"


def mois_a_telecharger():
    """Liste des (annee, mois) à récupérer sur la plage configurée."""
    couples = []
    for annee in range(ANNEE_DEBUT, ANNEE_FIN + 1):
        for mois in range(1, 13):
            couples.append((annee, mois))
    return couples


def nom_fichier(annee, mois):
    return f"yellow_tripdata_{annee}-{mois:02d}.parquet"


def url_fichier(annee, mois):
    return f"{URL_BASE}/{nom_fichier(annee, mois)}"


def chemin_fichier(annee, mois):
    return DOSSIER_DONNEES / nom_fichier(annee, mois)


# Motif générique pour lire TOUS les fichiers d'un coup avec DuckDB
def motif_parquet():
    return str(DOSSIER_DONNEES / "yellow_tripdata_*.parquet")


def afficher_config():
    couples = mois_a_telecharger()
    print("Configuration :")
    print(f"  Plage analysée : {ANNEE_DEBUT} à {ANNEE_FIN}")
    print(f"  Fichiers visés : {len(couples)} mois "
          f"(~{len(couples) * 50 / 1000:.1f} Go sur disque estimés)")


if __name__ == "__main__":
    afficher_config()
