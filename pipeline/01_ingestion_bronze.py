"""BRONZE LAYER: ingest OSM files into Parquet."""

import os
import gc
import glob
import time
import osmium
import pandas as pd

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOSSIER_RAW    = os.path.join(RACINE, "data", "raw")
DOSSIER_BRONZE = os.path.join(RACINE, "data", "bronze")

TAILLE_LOT = 50_000

PAYS = {
    "morocco":     ("MA", "Maroc"),
    "senegal":     ("SN", "Senegal"),
    "ivory-coast": ("CI", "Cote d Ivoire"),
    "cameroon":    ("CM", "Cameroun"),
    "ghana":       ("GH", "Ghana"),
    "gabon":       ("GA", "Gabon"),
    "rwanda":      ("RW", "Rwanda"),
    "benin":       ("BJ", "Benin"),
}

CLES_ACTIVITE = {
    "shop", "office", "craft", "industrial", "amenity",
    "tourism", "healthcare", "landuse", "man_made",
}

LANDUSE_RETENUS = {"industrial", "retail", "commercial", "quarry",
                   "farmland", "orchard", "vineyard", "forest"}
MANMADE_RETENUS = {"works", "silo", "storage_tank", "wastewater_plant"}

AMENITY_EXCLUS = {
    "school", "university", "college", "kindergarten", "hospital",
    "clinic", "doctors", "police", "fire_station", "townhall",
    "courthouse", "embassy", "prison", "place_of_worship",
    "bench", "waste_basket", "toilets", "drinking_water",
    "parking", "parking_space", "bicycle_parking", "shelter",
    "fountain", "grave_yard", "atm",
}


def a_valeur_economique(tags):
    """Decide whether the object belongs in the bronze layer."""
    if not tags.get("name"):
        return False

    if tags.get("amenity") in AMENITY_EXCLUS:
        return False

    if "landuse" in tags and tags["landuse"] not in LANDUSE_RETENUS:
        return False
    if "man_made" in tags and tags["man_made"] not in MANMADE_RETENUS:
        return False

    return bool(CLES_ACTIVITE & tags.keys())


class HandlerBronze(osmium.SimpleHandler):
    """Stream the .pbf file and write Parquet batches."""

    def __init__(self, code_pays, nom_pays, dossier_sortie):
        super().__init__()
        self.code_pays = code_pays
        self.nom_pays = nom_pays
        self.dossier = dossier_sortie
        self.tampon = []
        self.num_lot = 0
        self.total = 0
        self.scannes = 0
        self.debut = time.time()

    def _vider_tampon(self):
        if not self.tampon:
            return
        df = pd.DataFrame(self.tampon)
        chemin = os.path.join(self.dossier, f"part-{self.num_lot:04d}.parquet")
        df.to_parquet(chemin, engine="pyarrow", compression="snappy",
                      index=False)
        self.total += len(df)
        self.num_lot += 1
        self.tampon.clear()
        del df
        gc.collect()

    def _traiter(self, obj, lat, lon, type_osm):
        self.scannes += 1
        if self.scannes % 2_000_000 == 0:
            duree = time.time() - self.debut
            print(f"      {self.scannes:>12,} objects  |  "
                  f"{self.total + len(self.tampon):>7,} kept  |  "
                  f"{duree:.0f}s")

        tags = {t.k: t.v for t in obj.tags}
        if not a_valeur_economique(tags):
            return

        self.tampon.append({
            "osm_id":       obj.id,
            "osm_type":     type_osm,
            "code_pays":    self.code_pays,
            "pays":         self.nom_pays,
            "nom":          tags.get("name", ""),
            "nom_ar":       tags.get("name:ar", ""),
            "nom_en":       tags.get("name:en", ""),
            "shop":         tags.get("shop", ""),
            "office":       tags.get("office", ""),
            "craft":        tags.get("craft", ""),
            "industrial":   tags.get("industrial", ""),
            "amenity":      tags.get("amenity", ""),
            "tourism":      tags.get("tourism", ""),
            "landuse":      tags.get("landuse", ""),
            "man_made":     tags.get("man_made", ""),
            "healthcare":   tags.get("healthcare", ""),
            "phone":        tags.get("phone", ""),
            "contact_phone": tags.get("contact:phone", ""),
            "mobile":       tags.get("contact:mobile", "") or tags.get("mobile", ""),
            "email":        tags.get("email", ""),
            "contact_email": tags.get("contact:email", ""),
            "website":      tags.get("website", ""),
            "contact_website": tags.get("contact:website", ""),
            "facebook":     tags.get("contact:facebook", ""),
            "addr_street":  tags.get("addr:street", ""),
            "addr_number":  tags.get("addr:housenumber", ""),
            "addr_city":    tags.get("addr:city", "") or tags.get("addr:town", ""),
            "addr_postcode": tags.get("addr:postcode", ""),
            "addr_province": tags.get("addr:province", ""),
            "operator":     tags.get("operator", ""),
            "operator_type": tags.get("operator:type", ""),
            "brand":        tags.get("brand", ""),
            "opening_hours": tags.get("opening_hours", ""),
            "latitude":     lat,
            "longitude":    lon,
        })

        if len(self.tampon) >= TAILLE_LOT:
            self._vider_tampon()

    def node(self, n):
        if n.location.valid():
            self._traiter(n, n.location.lat, n.location.lon, "node")

    def area(self, a):
        try:
            c = a.envelope.center()
            self._traiter(a, c.lat, c.lon, "way")
        except Exception:
            pass

    def terminer(self):
        self._vider_tampon()


def ingerer(chemin_pbf):
    base = os.path.basename(chemin_pbf).lower()

    code, nom = None, None
    for cle, (c, n) in PAYS.items():
        if cle in base:
            code, nom = c, n
            break
    if not code:
        print(f"  {base} : unknown country, skipped")
        return None

    dossier = os.path.join(DOSSIER_BRONZE, f"pays={code}")
    os.makedirs(dossier, exist_ok=True)

    if glob.glob(os.path.join(dossier, "*.parquet")):
        print(f"  {nom:16s} already ingested, skipped")
        return None

    taille = os.path.getsize(chemin_pbf) / (1024 ** 2)
    print(f"\n  {nom}  ({taille:.0f} MB)")

    debut = time.time()
    h = HandlerBronze(code, nom, dossier)
    h.apply_file(chemin_pbf, locations=True)
    h.terminer()
    duree = time.time() - debut

    sortie_mo = sum(os.path.getsize(f) for f in
                    glob.glob(os.path.join(dossier, "*.parquet"))) / (1024 ** 2)

    print(f"      {h.scannes:,} objects scanned")
    print(f"      {h.total:,} kept  ->  {h.num_lot} Parquet file(s)")
    print(f"      {taille:.0f} MB -> {sortie_mo:.1f} MB "
          f"(compression x{taille / max(sortie_mo, 0.1):.0f})")
    print(f"      {duree:.0f}s")

    return {"pays": nom, "code": code, "scannes": h.scannes,
            "retenus": h.total, "fichiers": h.num_lot,
            "mo_entree": round(taille, 1), "mo_sortie": round(sortie_mo, 1),
            "secondes": round(duree)}


def main():
    os.makedirs(DOSSIER_RAW, exist_ok=True)
    os.makedirs(DOSSIER_BRONZE, exist_ok=True)

    fichiers = sorted(glob.glob(os.path.join(DOSSIER_RAW, "*.osm.pbf")))
    if not fichiers:
        print(f"No .pbf file in {DOSSIER_RAW}/")
        print("\nDownload the files from:")
        print("  https://download.geofabrik.de/africa.html")
        return

    print("=" * 64)
    print("BRONZE LAYER  -  OSM to Parquet ingestion")
    print(f"{len(fichiers)} file(s) to process")
    print(f"Batches of {TAILLE_LOT:,} rows (sized for 8 GB of RAM)")
    print("=" * 64)

    rapports = []
    debut = time.time()
    for f in fichiers:
        r = ingerer(f)
        if r:
            rapports.append(r)
        gc.collect()

    if not rapports:
        print("\nNothing new to ingest.")
        return

    df = pd.DataFrame(rapports)
    os.makedirs("data", exist_ok=True)
    df.to_csv(os.path.join(RACINE, "data", "rapport_ingestion.csv"), index=False, encoding="utf-8-sig")

    print("\n" + "=" * 64)
    print("SUMMARY")
    print("=" * 64)
    print(f"  Countries processed : {len(df)}")
    print(f"  Objects scanned     : {df['scannes'].sum():,}")
    print(f"  Entities kept       : {df['retenus'].sum():,}")
    print(f"  Retention rate      : "
          f"{df['retenus'].sum() / max(df['scannes'].sum(), 1) * 100:.2f} %")
    print(f"  Input volume        : {df['mo_entree'].sum():,.0f} MB")
    print(f"  Parquet volume      : {df['mo_sortie'].sum():,.1f} MB")
    print(f"  Compression         : "
          f"x{df['mo_entree'].sum() / max(df['mo_sortie'].sum(), 0.1):.0f}")
    print(f"  Total time          : {(time.time() - debut) / 60:.1f} min")

    print(f"\n  By country:")
    for _, r in df.sort_values("retenus", ascending=False).iterrows():
        print(f"    {r['pays']:16s} {r['retenus']:>8,} entities  "
              f"({r['mo_sortie']:>6.1f} MB)")

    print(f"\n  Output: {DOSSIER_BRONZE}/pays=XX/*.parquet")
    print(f"  Report: data/rapport_ingestion.csv")
    print("=" * 64)
    print("\n  Next step: run the silver notebook locally, or zip data/bronze/")
    print("  and upload it to Google Drive to run Spark on Colab.")


if __name__ == "__main__":
    main()
