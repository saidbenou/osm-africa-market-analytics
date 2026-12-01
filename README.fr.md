# Où lancer un logiciel de gestion en Afrique ?

[English](README.md) · **Français**

**Un projet de business analytics fondé sur le big data : de 151,9 millions d'objets OpenStreetMap à 1 356 organisations à contacter.**

`PySpark` · `architecture médaillon` · `osmium` · `Parquet` · `K-means` · `scikit-learn`

## La question

> Un éditeur de logiciel de facturation et de gestion pour TPE et PME veut s'étendre en Afrique : dans quel pays doit-il commencer, et quelles entreprises doit-il contacter en premier ?

**Réponse courte : le Maroc.** Il concentre 560 des 1 356 organisations jugées prioritaires dans huit pays africains, et il arrive premier avec les trois méthodes de classement testées.

## Le contexte

J'ai imaginé et mené ce projet pendant mon stage de fin d'année, à l'été 2026, dans le cadre de mon cycle d'ingénieur en Big Data & Analytics.

Une petite entreprise qui veut s'exporter n'a ni étude de marché ni fichier de prospects, et ces données coûtent cher. Pourtant, des millions d'entreprises sont déjà répertoriées gratuitement dans OpenStreetMap. L'objectif est donc du **business analytics** : transformer une donnée ouverte, massive et désordonnée en une décision commerciale argumentée.

## Architecture

```
.osm.pbf (8 pays, 873 Mo)
   │  osmium, lecture en flux
   ▼
BRONZE  143 214 lieux avec un nom et une activité (Parquet, 6,5 Mo)
   │  PySpark : normalisation, classification, dédoublonnage, exclusions
   ▼
SILVER  120 184 entreprises propres et scorées
   │  PySpark : agrégations, score de marché, MapReduce en RDD, cube
   ▼
GOLD    indicateurs par pays, secteur et ville ; 1 356 organisations prioritaires
   │  scikit-learn
   ▼
SEGMENTS  K-means, 10 groupes, silhouette 0,791
```

![Réduction des volumes](report/figures/fr/volumes.png)

## Le travail big data

- **Lecture en flux** des fichiers `.pbf` avec osmium : 151,9 millions d'objets parcourus en 79 minutes, sans charger un fichier entier en mémoire.
- **Architecture médaillon** : chaque couche est sauvegardée en Parquet partitionné, ce qui permet de rejouer une étape sans tout relancer.
- **PySpark sans UDF Python** : normalisation des téléphones par pays en expressions natives, dédoublonnage par fonctions de fenêtre (143 214 lignes en 5,9 s), clé d'organisation pour compter une seule fois les réseaux d'agences.
- **Exclusion des entités hors cible** (bureaux de poste, banques, administrations) : sans ce filtre, ces fiches très complètes dominaient le classement.
- **MapReduce explicite en RDD** comparé à l'API DataFrame : environ 5 fois plus lent (3,36 s contre 0,62 s sur Google Colab), et `reduceByKey` plus rapide que `groupByKey`.
- **Test de sensibilité** : le classement des pays est recalculé avec trois méthodes (score pondéré, somme des rangs, min-max).
- **Segmentation non supervisée** : K-means sur 17 variables, choix de K par le coude et la silhouette, visualisation par ACP.

## Résultats

![Maroc et Bénin](report/figures/fr/morocco_benin.png)

Le Maroc gagne par le volume d'organisations prioritaires, dont 57 % dans l'hébergement touristique. Le Bénin, 4e avec les trois méthodes, joint une plus grande part de ses entreprises mais en compte peu d'assez digitalisées : c'est un marché à travailler par téléphone et sur la durée.

![Familles d'entreprises](report/figures/fr/families.png)

Neuf entreprises sur dix n'ont aucun contact renseigné : le marché réellement adressable est bien plus petit que le volume brut.

La synthèse complète est dans [`report/synthese_fr.pdf`](report/synthese_fr.pdf) (version anglaise : [`report/summary_en.pdf`](report/summary_en.pdf)).

## Reproduire le traitement

Prérequis : Python 3.10 ou plus, Java 17 pour Spark.

```bash
pip install -r requirements.txt
```

1. Télécharger les extraits `.osm.pbf` des huit pays depuis [Geofabrik](https://download.geofabrik.de/africa.html) dans `data/raw/`. Le nom de chaque fichier doit contenir le nom anglais du pays utilisé par le script : `morocco`, `senegal`, `ivory-coast`, `cameroon`, `ghana`, `gabon`, `rwanda`, `benin`.
2. Construire la couche bronze :
   ```bash
   python pipeline/01_ingestion_bronze.py
   ```
3. Exécuter dans l'ordre, depuis le dossier `pipeline/`, les notebooks `02_silver_spark.ipynb`, `03_gold_spark.ipynb` et `04_clustering.ipynb`. Ils fonctionnent en local ou sur Google Colab.

Les notebooks et le script sont commentés en anglais. Les noms de colonnes et les catégories (secteurs, noms de pays) restent en français, car le pipeline s'appuie dessus.

Sous Windows, définir `PYSPARK_PYTHON` avec le chemin complet de `python.exe` si les cellules RDD échouent.

Les résultats sont écrits dans `data/` et `segments/`, qui ne sont pas versionnés. Le dossier [`results/`](results/) contient les métriques globales de l'exécution de référence.

L'entrepôt de données DuckDB du projet d'origine (schéma en étoile, 36 tests de qualité) n'est pas publié, car il intègre des données internes de l'entreprise.

## Données personnelles

Les fichiers produits contiennent les coordonnées publiques d'entreprises, dont des adresses de messagerie parfois nominatives. Ils ne sont pas publiés ici. Toute utilisation commerciale doit respecter la loi marocaine 09-08 et les règles équivalentes des autres pays. Le pipeline ne conserve que les e-mails génériques (`contact@`, `info@`…).

## Limites

- OpenStreetMap recense mieux les commerces visibles que les entreprises B2B : les volumes sont des minimums.
- Seuls les points OSM sont ingérés ; les entreprises dessinées comme surfaces (usines, entrepôts) manquent.
- Le score de qualification est fixé a priori et n'a pas été validé par des conversions réelles.

## Licences

- Code : [MIT](LICENSE).
- Données : © contributeurs [OpenStreetMap](https://www.openstreetmap.org/copyright), sous licence [ODbL](https://opendatacommons.org/licenses/odbl/). Les résultats dérivés publiés ici sont mis à disposition sous la même licence.

## Auteur

Said Benoukhanchouch, cycle d'ingénieur Big Data & Analytics.
