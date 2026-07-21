"""
02_analyse_taxi.py
------------------
Analyse de PLUSIEURS ANNÉES de courses de taxi jaune de New York (données
réelles TLC) avec DuckDB, directement sur les fichiers Parquet, sans jamais
les charger entièrement en mémoire.

DÉMARCHE EN DEUX TEMPS :
  1. NETTOYAGE : vue "courses_propres" excluant les enregistrements aberrants,
     avec un rapport de ce qui a été retiré.
  2. ANALYSE + VISUALISATION : les analyses portent sur la vue nettoyée. Chaque
     analyse est affichée dans le terminal ET enregistrée en graphique PNG
     dans le dossier graphiques/.

Tous les chemins proviennent de config.py.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import config  # noqa: E402
import duckdb  # noqa: E402
import glob  # noqa: E402

import matplotlib
matplotlib.use("Agg")   # backend sans écran : on enregistre des fichiers
import matplotlib.pyplot as plt  # noqa: E402

ANNEE_MIN = config.ANNEE_DEBUT
ANNEE_MAX = config.ANNEE_FIN
SOURCE_BRUTE = f"read_parquet('{config.motif_parquet()}', union_by_name=true)"

DOSSIER_GRAPHIQUES = config.DOSSIER_PROJET / "graphiques"

# Palette simple et cohérente
COULEUR = "#f2b134"        # jaune taxi
COULEUR2 = "#1b6ca8"       # bleu d'accent

con = duckdb.connect()


def sep(t):
    print("\n" + "=" * 64 + "\n" + t + "\n" + "=" * 64)


def style_axes(ax, titre, xlabel, ylabel):
    ax.set_title(titre, fontsize=13, fontweight="bold", pad=12)
    ax.set_xlabel(xlabel, fontsize=10)
    ax.set_ylabel(ylabel, fontsize=10)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", alpha=0.3)


def enregistrer(fig, nom):
    DOSSIER_GRAPHIQUES.mkdir(parents=True, exist_ok=True)
    chemin = DOSSIER_GRAPHIQUES / nom
    fig.tight_layout()
    fig.savefig(chemin, dpi=120, bbox_inches="tight")
    plt.close(fig)
    print(f"  -> graphique enregistré : graphiques/{nom}")


def verifier_fichiers():
    fichiers = glob.glob(config.motif_parquet())
    if not fichiers:
        print("Aucun fichier Parquet trouvé dans data/.")
        print("Lance d'abord : python src/01_telecharger.py  (ou python run.py)")
        sys.exit(1)
    return fichiers


# ---------------------------------------------------------------------------
# ÉTAPE 1 : NETTOYAGE
# ---------------------------------------------------------------------------
def nettoyer_et_rapporter(fichiers):
    sep("ÉTAPE 1 — Nettoyage des données (validation avant analyse)")
    taille_go = sum(Path(f).stat().st_size for f in fichiers) / 1e9
    print(f"Fichiers : {len(fichiers)}  |  sur disque : {taille_go:.2f} Go\n")

    condition_valide = f"""
        YEAR(tpep_pickup_datetime) BETWEEN {ANNEE_MIN} AND {ANNEE_MAX}
        AND tpep_dropoff_datetime > tpep_pickup_datetime
        AND trip_distance > 0
        AND fare_amount >= 0
        AND total_amount > 0 AND total_amount < 500
        AND passenger_count > 0
    """

    rapport = con.sql(f"""
        SELECT
            COUNT(*) AS total_brut,
            SUM(CASE WHEN YEAR(tpep_pickup_datetime) NOT BETWEEN {ANNEE_MIN} AND {ANNEE_MAX}
                     THEN 1 ELSE 0 END) AS date_hors_plage,
            SUM(CASE WHEN tpep_dropoff_datetime <= tpep_pickup_datetime
                     THEN 1 ELSE 0 END) AS depose_avant_prise,
            SUM(CASE WHEN trip_distance <= 0 THEN 1 ELSE 0 END) AS distance_nulle,
            SUM(CASE WHEN fare_amount < 0 THEN 1 ELSE 0 END) AS tarif_negatif,
            SUM(CASE WHEN total_amount <= 0 OR total_amount >= 500
                     THEN 1 ELSE 0 END) AS total_aberrant,
            SUM(CASE WHEN passenger_count <= 0 OR passenger_count IS NULL
                     THEN 1 ELSE 0 END) AS passager_invalide
        FROM {SOURCE_BRUTE}
    """).df()

    total_brut = int(rapport['total_brut'].iloc[0])
    print(f"  {'Courses brutes (avant nettoyage)':38s} : {total_brut:>12,}")
    print("  " + "-" * 54)
    print("  Lignes signalées par critère (peuvent se recouper) :")
    criteres = [
        ('date_hors_plage', 'Date hors plage plausible'),
        ('depose_avant_prise', 'Dépose avant prise en charge'),
        ('distance_nulle', 'Distance nulle ou négative'),
        ('tarif_negatif', 'Tarif négatif'),
        ('total_aberrant', 'Total <= 0 ou >= 500 $'),
        ('passager_invalide', 'Passagers = 0 ou manquant'),
    ]
    labels, valeurs = [], []
    for col, label in criteres:
        n = int(rapport[col].iloc[0])
        print(f"    {label:36s} : {n:>12,} ({n/total_brut*100:.2f} %)")
        labels.append(label)
        valeurs.append(n)

    con.sql(f"""
        CREATE OR REPLACE VIEW courses_propres AS
        SELECT * FROM {SOURCE_BRUTE} WHERE {condition_valide}
    """)
    total_propre = con.sql("SELECT COUNT(*) FROM courses_propres").fetchone()[0]
    retire = total_brut - total_propre
    print("  " + "-" * 54)
    print(f"  {'Courses conservées (après nettoyage)':38s} : {total_propre:>12,}")
    print(f"  {'Courses retirées au total':38s} : {retire:>12,} "
          f"({retire/total_brut*100:.2f} %)")

    # Graphique : anomalies retirées par critère
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.barh(labels, valeurs, color=COULEUR2)
    ax.invert_yaxis()
    for i, v in enumerate(valeurs):
        ax.text(v, i, f" {v:,}", va="center", fontsize=9)
    style_axes(ax, "Anomalies détectées par critère (données brutes)",
               "Nombre de courses signalées", "")
    enregistrer(fig, "00_rapport_nettoyage.png")


# ---------------------------------------------------------------------------
# ÉTAPE 2 : ANALYSES + GRAPHIQUES
# ---------------------------------------------------------------------------
def courses_par_mois():
    sep("2. Nombre de courses par mois, une droite par année")
    # Un point par (année, mois) : c'est la base du graphique multi-lignes.
    r = con.sql("""
        SELECT YEAR(tpep_pickup_datetime)  AS annee,
               MONTH(tpep_pickup_datetime) AS mois,
               COUNT(*)                     AS n_courses
        FROM courses_propres
        GROUP BY annee, mois
        ORDER BY annee, mois
    """).df()

    # Aperçu texte : total par année (le détail mensuel est dans le graphique)
    for annee in sorted(r['annee'].unique()):
        sous = r[r['annee'] == annee]
        print(f"  {int(annee)} : {int(sous['n_courses'].sum()):>12,} courses "
              f"sur {len(sous)} mois")

    # Graphique : une droite connectée (twoway connected) par année.
    MOIS_NOMS = ["Jan", "Fév", "Mar", "Avr", "Mai", "Juin",
                 "Juil", "Août", "Sep", "Oct", "Nov", "Déc"]
    fig, ax = plt.subplots(figsize=(11, 6))
    for annee in sorted(r['annee'].unique()):
        sous = r[r['annee'] == annee].sort_values('mois')
        ax.plot(sous['mois'], sous['n_courses'] / 1e6,
                marker="o", linewidth=2, label=str(int(annee)))
    ax.set_xticks(range(1, 13))
    ax.set_xticklabels(MOIS_NOMS)
    ax.legend(title="Année", frameon=False)
    style_axes(ax, "Nombre de courses par mois, par année",
               "Mois", "Millions de courses")
    enregistrer(fig, "01_courses_par_mois.png")


def volume_par_heure():
    sep("3. Volume de courses par heure de la journée")
    r = con.sql("""
        SELECT HOUR(tpep_pickup_datetime) AS heure, COUNT(*) AS n_courses
        FROM courses_propres GROUP BY heure ORDER BY heure
    """).df()
    for _, row in r.iterrows():
        print(f"  {int(row['heure']):02d}h : {int(row['n_courses']):,}")

    fig, ax = plt.subplots(figsize=(11, 5))
    ax.bar(r['heure'], r['n_courses'] / 1e6, color=COULEUR, width=0.8)
    ax.set_xticks(range(0, 24))
    style_axes(ax, "Volume de courses par heure de la journée",
               "Heure de prise en charge", "Millions de courses")
    enregistrer(fig, "02_courses_par_heure.png")


def pourboire_par_paiement():
    sep("4. Pourboire moyen selon le mode de paiement")
    r = con.sql("""
        SELECT
            CASE payment_type WHEN 1 THEN 'Carte' WHEN 2 THEN 'Espèces'
                 WHEN 3 THEN 'Gratuit' WHEN 4 THEN 'Litige'
                 ELSE 'Autre' END AS mode_paiement,
            COUNT(*) AS n_courses,
            ROUND(AVG(tip_amount), 2) AS pourboire_moyen
        FROM courses_propres
        WHERE fare_amount > 0
        GROUP BY mode_paiement ORDER BY n_courses DESC
    """).df()
    print(r.to_string(index=False))
    print("\nLes paiements par carte génèrent un pourboire bien supérieur")
    print("(les pourboires en espèces ne sont pas enregistrés).")
    # Pas de graphique ici : le tableau ci-dessus suffit, le contraste est net.


def evolution_tarif_mensuel():
    sep("5. Tarif moyen par mois, une droite par année (WINDOW FUNCTION)")
    # Tarif moyen par (année, mois). La window function calcule en plus la
    # variation d'un mois à l'autre à l'intérieur de chaque année.
    r = con.sql("""
        WITH par_mois AS (
            SELECT YEAR(tpep_pickup_datetime)  AS annee,
                   MONTH(tpep_pickup_datetime) AS mois,
                   AVG(total_amount)            AS total_moyen
            FROM courses_propres
            GROUP BY annee, mois
        )
        SELECT annee, mois,
               ROUND(total_moyen, 2) AS total_moyen,
               ROUND(total_moyen - LAG(total_moyen)
                     OVER (PARTITION BY annee ORDER BY mois), 2) AS variation_mois
        FROM par_mois
        ORDER BY annee, mois
    """).df()

    # Aperçu texte : tarif moyen annuel (le détail mensuel est dans le graphique)
    for annee in sorted(r['annee'].unique()):
        sous = r[r['annee'] == annee]
        print(f"  {int(annee)} : tarif moyen {sous['total_moyen'].mean():.2f} $ "
              f"(sur {len(sous)} mois)")

    MOIS_NOMS = ["Jan", "Fév", "Mar", "Avr", "Mai", "Juin",
                 "Juil", "Août", "Sep", "Oct", "Nov", "Déc"]
    fig, ax = plt.subplots(figsize=(11, 6))
    for annee in sorted(r['annee'].unique()):
        sous = r[r['annee'] == annee].sort_values('mois')
        ax.plot(sous['mois'], sous['total_moyen'],
                marker="o", linewidth=2, label=str(int(annee)))
    ax.set_xticks(range(1, 13))
    ax.set_xticklabels(MOIS_NOMS)
    ax.legend(title="Année", frameon=False)
    style_axes(ax, "Tarif moyen par mois, par année",
               "Mois", "Total moyen par course ($)")
    enregistrer(fig, "03_tarif_par_mois.png")


if __name__ == "__main__":
    fichiers = verifier_fichiers()
    nettoyer_et_rapporter(fichiers)
    courses_par_mois()
    volume_par_heure()
    pourboire_par_paiement()
    evolution_tarif_mensuel()
    print(f"\nTerminé. Graphiques dans : {DOSSIER_GRAPHIQUES}")
