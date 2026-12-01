# Where should a business software launch in Africa?

**English** · [Français](README.fr.md)

**A business analytics project built on big data: from 151.9 million OpenStreetMap objects to 1,356 organisations to contact.**

`PySpark` · `medallion architecture` · `osmium` · `Parquet` · `K-means` · `scikit-learn`

## The question

> A publisher of invoicing and management software for small businesses wants to expand into Africa: which country should it start with, and which businesses should it contact first?

**Short answer: Morocco.** It holds 560 of the 1,356 organisations rated as priority prospects across eight African countries, and it ranks first with all three ranking methods tested.

## Background

I came up with this project and carried it out during my final-year internship in the summer of 2026, as part of my engineering degree in Big Data & Analytics.

A small company that wants to expand abroad has neither a market study nor a prospect list, and such data is expensive. Yet millions of businesses are already listed for free in OpenStreetMap. The goal is therefore **business analytics**: turning open, massive and messy data into a well-argued commercial decision.

## Architecture

```
.osm.pbf (8 countries, 873 MB)
   │  osmium, streaming read
   ▼
BRONZE  143,214 places with a name and an activity (Parquet, 6.5 MB)
   │  PySpark: normalisation, classification, deduplication, exclusions
   ▼
SILVER  120,184 clean, scored businesses
   │  PySpark: aggregates, market score, RDD MapReduce, cube
   ▼
GOLD    indicators by country, sector and city; 1,356 priority organisations
   │  scikit-learn
   ▼
SEGMENTS  K-means, 10 groups, silhouette 0.791
```

![Volume reduction](report/figures/en/volumes.png)

## The big data work

- **Streaming reads** of the `.pbf` files with osmium: 151.9 million objects processed in 79 minutes, without ever loading a whole file into memory.
- **Medallion architecture**: each layer is stored as partitioned Parquet, so any step can be replayed without re-running everything.
- **PySpark without Python UDFs**: country-specific phone normalisation with native expressions, deduplication with window functions (143,214 rows in 5.9 s), and an organisation key so that branch networks are counted only once.
- **Excluding out-of-target entities** (post offices, banks, public administrations): without this filter, these very complete records dominated the ranking.
- **Explicit RDD MapReduce** compared with the DataFrame API: about 5 times slower (3.36 s versus 0.62 s on Google Colab), and `reduceByKey` faster than `groupByKey`.
- **Sensitivity test**: the country ranking is recomputed with three methods (weighted score, sum of ranks, min-max).
- **Unsupervised segmentation**: K-means on 17 variables, K chosen with the elbow and silhouette methods, PCA visualisation.

## Results

![Morocco and Benin](report/figures/en/morocco_benin.png)

Morocco wins on the number of priority organisations, 57 % of them in tourist accommodation. Benin, 4th with all three methods, can reach a larger share of its businesses but has few that are digital enough: it is a market to work by phone and over time.

![Business families](report/figures/en/families.png)

Nine businesses out of ten have no contact details at all: the truly addressable market is much smaller than the raw volume.

The full summary is in [`report/summary_en.pdf`](report/summary_en.pdf) (French version: [`report/synthese_fr.pdf`](report/synthese_fr.pdf)).

## Reproducing the pipeline

Requirements: Python 3.10 or later, Java 17 for Spark.

```bash
pip install -r requirements.txt
```

1. Download the `.osm.pbf` extracts of the eight countries from [Geofabrik](https://download.geofabrik.de/africa.html) into `data/raw/`. Each file name must contain the English country name used by the script: `morocco`, `senegal`, `ivory-coast`, `cameroon`, `ghana`, `gabon`, `rwanda`, `benin`.
2. Build the bronze layer:
   ```bash
   python pipeline/01_ingestion_bronze.py
   ```
3. Run, in order and from the `pipeline/` folder, the notebooks `02_silver_spark.ipynb`, `03_gold_spark.ipynb` and `04_clustering.ipynb`. They work locally or on Google Colab.

Notebooks and script are written in English. Column names and category values (sectors, country names) stay in French, because the pipeline relies on them.

On Windows, set `PYSPARK_PYTHON` to the full path of `python.exe` if the RDD cells fail.

Outputs are written to `data/` and `segments/`, which are not versioned. The [`results/`](results/) folder holds the overall metrics of the reference run.

The original project also included a DuckDB data warehouse (star schema, 36 quality tests). It is not published because it contains internal company data.

## Personal data

The generated files contain public contact details of businesses, including mailbox addresses that are sometimes personal. They are not published here. Any commercial use must comply with Moroccan law 09-08 and the equivalent rules of the other countries. The pipeline only keeps generic emails (`contact@`, `info@`…).

## Limitations

- OpenStreetMap lists visible shops better than B2B companies: volumes are minimums.
- Only OSM points are ingested; businesses drawn as areas (factories, warehouses) are missing.
- The qualification score is set a priori and has not been validated against real conversions.

## Licences

- Code: [MIT](LICENSE).
- Data: © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors, under the [ODbL](https://opendatacommons.org/licenses/odbl/). The derived results published here are made available under the same licence.

## Author

Said Benoukhanchouch, engineering degree in Big Data & Analytics.
