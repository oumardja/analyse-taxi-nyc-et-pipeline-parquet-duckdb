"""
03_demonstration_memoire.py
---------------------------
Démonstration CONCRÈTE du dépassement mémoire.

L'idée : sur plusieurs années de données, essayer de tout charger en mémoire
avec pandas ÉCHOUE sur un PC de 16 Go (erreur mémoire), alors que la même
analyse en SQL avec DuckDB RÉUSSIT, car elle ne charge jamais tout d'un coup.

Ce script :
  1. Compte les lignes et estime l'empreinte mémoire d'un chargement pandas.
  2. Tente réellement pandas.read_parquet sur l'ensemble (peut planter — c'est
     le but ; l'erreur est capturée et expliquée).
  3. Fait la MÊME agrégation avec DuckDB, qui réussit sans problème.

⚠️ AVERTISSEMENT : l'étape 2 peut consommer toute ta RAM et rendre ton PC
   momentanément lent. Elle est conçue pour échouer proprement, mais si tu
   préfères ne pas la lancer, réponds 'n' quand le script le demande.

Tous les chemins proviennent de config.py.
"""
import sys
import glob
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import config  # noqa: E402
import duckdb  # noqa: E402

MOTIF = config.motif_parquet()
SOURCE = f"read_parquet('{MOTIF}', union_by_name=true)"


def sep(t):
    print("\n" + "=" * 64 + "\n" + t + "\n" + "=" * 64)


def etape_estimation():
    sep("1. Estimation de l'empreinte mémoire")
    fichiers = glob.glob(MOTIF)
    if not fichiers:
        print("Aucun fichier trouvé. Lance d'abord python run.py.")
        sys.exit(1)
    taille_go = sum(Path(f).stat().st_size for f in fichiers) / 1e9
    n = duckdb.sql(f"SELECT COUNT(*) FROM {SOURCE}").fetchone()[0]
    ram_estimee = n * 250 / 1e9
    print(f"Fichiers          : {len(fichiers)}")
    print(f"Sur disque        : {taille_go:.2f} Go (compressé)")
    print(f"Courses           : {n:,}")
    print(f"RAM estimée pandas : ~{ram_estimee:.0f} Go (décompressé)")
    return ram_estimee


def etape_pandas():
    sep("2. Tentative de chargement complet avec pandas")
    print("On tente pandas.read_parquet sur TOUS les fichiers d'un coup.")
    print("Sur un PC de 16 Go, cela devrait échouer par manque de mémoire.\n")

    reponse = input("Lancer cette étape à risque ? [o/N] ").strip().lower()
    if reponse not in ("o", "oui", "y", "yes"):
        print("Étape ignorée (choix de l'utilisateur).")
        return

    import pandas as pd
    fichiers = sorted(glob.glob(MOTIF))
    try:
        print("Chargement en cours... (peut être long et saturer la RAM)")
        # Concaténer tous les fichiers en un seul DataFrame -> gros pic mémoire
        cadres = [pd.read_parquet(f) for f in fichiers]
        df = pd.concat(cadres, ignore_index=True)
        print(f"pandas a réussi : {len(df):,} lignes chargées.")
        print("(Ta machine a assez de RAM cette fois — essaie une plage d'années")
        print(" plus large dans config.py pour forcer le dépassement.)")
    except MemoryError:
        print("\n>>> MemoryError : pandas a manqué de mémoire, comme prévu.")
        print("    C'est exactement la limite que DuckDB permet de dépasser.")
    except Exception as e:
        print(f"\n>>> Échec du chargement pandas : {type(e).__name__}")
        print(f"    {str(e)[:200]}")
        print("    Le chargement complet en mémoire n'est pas viable ici.")


def etape_duckdb():
    sep("3. La même analyse avec DuckDB (réussit sans tout charger)")
    r = duckdb.sql(f"""
        SELECT
            CASE payment_type WHEN 1 THEN 'Carte' WHEN 2 THEN 'Espèces'
                 ELSE 'Autre' END AS mode_paiement,
            COUNT(*) AS n_courses,
            ROUND(AVG(total_amount), 2) AS total_moyen
        FROM {SOURCE}
        WHERE total_amount > 0 AND total_amount < 500
        GROUP BY mode_paiement ORDER BY n_courses DESC
    """).df()
    print(r.to_string(index=False))
    print("\nDuckDB a agrégé l'ensemble en streaming, sans jamais tout charger.")
    print("C'est le cœur du traitement hors-mémoire : le volume peut dépasser")
    print("la RAM, l'analyse aboutit quand même.")


if __name__ == "__main__":
    etape_estimation()
    etape_pandas()
    etape_duckdb()
    print("\nTerminé.")
