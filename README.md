# Analyse multi-années des taxis de New York (données TLC) avec DuckDB

Analyse de **plusieurs années** de courses de taxis jaunes de New York publiées
par la *Taxi & Limousine Commission* (TLC), au format Parquet. Le projet
télécharge un ensemble de fichiers (des dizaines de millions à plus de cent
millions de courses selon la plage), puis en tire des résultats en SQL via
[DuckDB](https://duckdb.org/), **sans jamais charger l'ensemble en mémoire**.

L'objectif est de démontrer un cas où le volume **dépasse réellement la mémoire
vive** d'un PC ordinaire (16 Go) : un chargement complet avec `pandas` échoue,
alors que DuckDB analyse le tout en streaming.

## Démarrage rapide

```bash
# 1. Installer les dépendances
pip install pandas pyarrow duckdb matplotlib

# 2. Télécharger plusieurs années + analyser
python run.py
```

L'analyse affiche les résultats dans le terminal **et** enregistre des
graphiques PNG dans le dossier `graphiques/` (courses par heure, par année,
pourboires, évolution des tarifs, rapport de nettoyage).

Par défaut, le projet récupère **2021 à 2023** (36 fichiers mensuels, ~1,8 Go
sur disque). Pour changer la plage, modifie `ANNEE_DEBUT` et `ANNEE_FIN` dans
`config.py`.

> Le téléchargement prend quelques minutes et occupe ~2 Go de disque. Les
> fichiers ne sont téléchargés qu'une fois (reprise possible si interrompu).

## Démonstration du dépassement mémoire

```bash
python src/03_demonstration_memoire.py
```

Ce script tente de charger tout l'ensemble avec `pandas` (ce qui échoue par
manque de mémoire sur 16 Go), puis fait la même analyse avec DuckDB (qui
réussit). Il demande confirmation avant l'étape à risque.

## Structure

```
projet_taxi/
├── README.md
├── config.py                       # plage d'années + URLs (lignes modifiables)
├── run.py                          # télécharge puis analyse
├── graphiques/                     # graphiques PNG générés (portfolio)
└── src/
    ├── 01_telecharger.py           # télécharge N années de fichiers Parquet
    ├── 02_analyse_taxi.py          # analyse + génération des graphiques
    └── 03_demonstration_memoire.py # pandas plante vs DuckDB réussit
```

## Analyses réalisées

Le script suit une démarche en deux temps, comme un vrai pipeline de données :

**Étape 1 — Nettoyage (avant toute analyse).** On définit une vue de données
validées qui exclut les enregistrements aberrants (dates impossibles, distances
nulles, tarifs négatifs, totaux hors plage, passagers manquants). Un rapport
affiche combien de lignes chaque critère élimine, et le taux global retiré.

**Étape 2 — Analyses (sur données propres uniquement).**

| # | Analyse | Ce qu'on apprend |
|---|---------|------------------|
| 2 | Courses par mois, par année | La saisonnalité, une droite connectée par année (comparaison inter-annuelle) |
| 3 | Volume par heure | Les pics de demande dans la journée |
| 4 | Pourboire par mode de paiement | La carte génère bien plus de pourboire que l'espèce (tableau console) |
| 5 | Tarif par mois, par année | La saisonnalité des tarifs, une droite par année (window function) |

Cette séparation « données brutes → données validées → analyses » reflète la
logique professionnelle d'un pipeline (parfois appelée Bronze → Silver → Gold).

## Notes techniques

- **Lecture d'un dossier de fichiers d'un coup** : `read_parquet('...*.parquet')`
  traite tous les fichiers comme une seule table logique.
- **Réconciliation de schéma** : les fichiers du TLC n'ont pas tous exactement
  le même schéma selon les années (types de colonnes différents, colonne
  `airport_fee` absente des fichiers anciens). L'option `union_by_name=true` de
  DuckDB aligne les colonnes par nom et remplit par `NULL` celles qui manquent,
  ce qui évite les erreurs de lecture. C'est un cas concret de « données
  historiques et complexes » à harmoniser.
- **Hors-mémoire** : DuckDB agrège en streaming, avec une empreinte mémoire
  bornée. Le volume total peut dépasser la RAM disponible sans faire échouer
  l'analyse — contrairement à un `pandas.read_parquet()` global.
- **Fonction de fenêtre** : `LAG()` sert à calculer la variation du tarif moyen
  d'une année sur l'autre.

## Avertissement

Les données sont fournies par des tiers au TLC, qui ne garantit pas leur
exactitude. Le contrôle qualité (section 5) illustre pourquoi une étape de
validation est indispensable avant analyse.
