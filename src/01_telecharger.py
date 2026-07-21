"""
01_telecharger.py
-----------------
Télécharge PLUSIEURS ANNÉES de fichiers Parquet de taxis jaunes de New York
(données TLC), selon la plage définie dans config.py.

- Chaque fichier n'est téléchargé qu'une fois (reprise possible si interrompu).
- Un mois indisponible (trop récent, non encore publié) est simplement ignoré
  avec un avertissement, sans arrêter le reste.
"""
import sys
import urllib.request
import urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import config  # noqa: E402


def telecharger_un(annee, mois):
    cible = config.chemin_fichier(annee, mois)
    if cible.exists():
        return "deja", cible.stat().st_size

    url = config.url_fichier(annee, mois)
    try:
        chemin_tmp = cible.with_suffix(".parquet.tmp")
        urllib.request.urlretrieve(url, chemin_tmp)
        chemin_tmp.rename(cible)
        return "ok", cible.stat().st_size
    except urllib.error.HTTPError as e:
        if e.code == 403 or e.code == 404:
            return "absent", 0
        return "erreur", 0
    except Exception:
        return "erreur", 0


def telecharger_tout():
    config.DOSSIER_DONNEES.mkdir(parents=True, exist_ok=True)
    couples = config.mois_a_telecharger()

    total_octets = 0
    n_ok = n_deja = n_absent = n_err = 0

    print(f"{len(couples)} fichiers à récupérer "
          f"({config.ANNEE_DEBUT}–{config.ANNEE_FIN})...\n")

    for i, (annee, mois) in enumerate(couples, 1):
        statut, taille = telecharger_un(annee, mois)
        total_octets += taille
        nom = config.nom_fichier(annee, mois)

        if statut == "ok":
            n_ok += 1
            print(f"  [{i:2d}/{len(couples)}] {nom}  téléchargé "
                  f"({taille/1e6:.1f} Mo)")
        elif statut == "deja":
            n_deja += 1
            print(f"  [{i:2d}/{len(couples)}] {nom}  déjà présent")
        elif statut == "absent":
            n_absent += 1
            print(f"  [{i:2d}/{len(couples)}] {nom}  indisponible (ignoré)")
        else:
            n_err += 1
            print(f"  [{i:2d}/{len(couples)}] {nom}  ERREUR (ignoré)")

    print(f"\nRésumé : {n_ok} téléchargés, {n_deja} déjà présents, "
          f"{n_absent} indisponibles, {n_err} erreurs.")
    print(f"Volume total sur disque : {total_octets/1e9:.2f} Go")

    if n_ok + n_deja == 0:
        print("\nAucun fichier disponible. Vérifie ta connexion ou la plage "
              "d'années dans config.py.")
        sys.exit(1)


if __name__ == "__main__":
    telecharger_tout()
