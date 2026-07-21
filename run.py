"""
run.py — Point d'entrée du projet (version multi-années).

Utilisation :
    python run.py

Enchaîne :
    1. Téléchargement de plusieurs années de données taxi NYC (config.py)
    2. Analyse complète de l'ensemble avec DuckDB (SQL, hors-mémoire)

La démonstration du dépassement mémoire (pandas qui plante vs DuckDB qui
réussit) est dans un script séparé, à lancer à part car elle peut saturer
la RAM :
    python src/03_demonstration_memoire.py

Pour changer la plage d'années, modifie ANNEE_DEBUT / ANNEE_FIN dans config.py.
"""
import sys
import runpy
from pathlib import Path
RACINE = Path(__file__).resolve().parent
sys.path.insert(0, str(RACINE))
import config  # noqa: E402


def verifier_dependances():
    manquantes = [m for m in ("pandas", "pyarrow", "duckdb", "matplotlib") if _absent(m)]
    if manquantes:
        print("Dépendances manquantes :", ", ".join(manquantes))
        print("Installe-les avec :\n    pip install pandas pyarrow duckdb matplotlib")
        sys.exit(1)


def _absent(module):
    try:
        __import__(module)
        return False
    except ImportError:
        return True


def titre(t):
    print("\n" + "#" * 64 + "\n#  " + t + "\n" + "#" * 64)


def lancer(nom):
    runpy.run_path(str(RACINE / "src" / nom), run_name="__main__")


def main():
    verifier_dependances()
    config.afficher_config()
    titre("ÉTAPE 1/2 — Téléchargement des données réelles (plusieurs années)")
    lancer("01_telecharger.py")
    titre("ÉTAPE 2/2 — Analyse de l'ensemble avec DuckDB")
    lancer("02_analyse_taxi.py")
    titre("PIPELINE TERMINÉ")
    print("Pour la démonstration du dépassement mémoire (pandas vs DuckDB) :")
    print("    python src/03_demonstration_memoire.py")


if __name__ == "__main__":
    main()
