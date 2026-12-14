import io
import json
import os
import zipfile
import pandas as pd
import requests

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
os.makedirs(DATA_DIR, exist_ok=True)

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}


def download_fao_food_security():
    print("--- 1. Downloading FAO Suite of Food Security Indicators ---")
    zip_path = os.path.join(DATA_DIR, "fao_food_security_raw.zip")
    csv_out = os.path.join(DATA_DIR, "UN_food_security.csv")

    candidate_urls = []
    try:
        r = requests.get("https://bulks-faostat.fao.org/production/datasets_E.json", headers=HEADERS, timeout=20)
        if r.ok:
            meta = r.json()
            datasets = meta.get("Datasets", {}).get("Dataset", [])
            for ds in datasets:
                if ds.get("DatasetCode") == "FS" or "Food Security" in ds.get("DatasetName", ""):
                    print("Found FAO catalog entry:", ds.get("DatasetCode"), ds.get("DatasetName"), ds.get("FileLocation"))
                    if ds.get("FileLocation"):
                        candidate_urls.append(ds["FileLocation"])
    except Exception as e:
        print("Catalog lookup warning:", e)

    candidate_urls.extend([
        "https://bulks-faostat.fao.org/production/Food_Security_E_All_Data_(Normalized).zip",
        "https://fenixservices.fao.org/faostat/static/bulkdownloads/Food_Security_E_All_Data_(Normalized).zip",
        "https://bulks-faostat.fao.org/production/FS_E_All_Data_(Normalized).zip",
    ])

    downloaded = False
    for url in candidate_urls:
        try:
            print("Trying FAO URL:", url)
            resp = requests.get(url, headers=HEADERS, timeout=60, stream=True)
            if resp.status_code == 200:
                with open(zip_path, "wb") as f:
                    for chunk in resp.iter_content(chunk_size=1024 * 256):
                        if chunk:
                            f.write(chunk)
                print("Downloaded zip bytes:", os.path.getsize(zip_path))
                downloaded = True
                break
            else:
                print("HTTP", resp.status_code)
        except Exception as e:
            print("Download error:", e)

    if not downloaded:
        raise RuntimeError("Could not download FAO Food Security bulk zip from any candidate URL.")

    with zipfile.ZipFile(zip_path, "r") as z:
        print("Zip contents:", z.namelist())
        csv_names = [n for n in z.namelist() if n.lower().endswith(".csv") and "flags" not in n.lower() and "area" not in n.lower() and "item" not in n.lower()]
        if not csv_names:
            csv_names = [n for n in z.namelist() if n.lower().endswith(".csv")]
        target_name = sorted(csv_names, key=lambda n: z.getinfo(n).file_size, reverse=True)[0]
        print("Extracting main CSV:", target_name)
        with z.open(target_name) as src:
            raw_df = pd.read_csv(src, dtype=str, encoding="latin-1")

    print("Raw FAO bulk shape:", raw_df.shape)
    print("Raw FAO bulk columns:", raw_df.columns.tolist())
    raw_df.to_csv(os.path.join(DATA_DIR, "fao_fs_full_raw.csv"), index=False, encoding="utf-8-sig")

    # Filter to the 8 SDG 2.1.1 & 2.1.2 indicators from the PDF and individual countries (Area Code < 1000 or M49 < 900)
    target_items = {
        "210011", "210041",
        "210071", "210071F", "210071M",
        "210401", "210401F", "210401M",
    }
    item_col = "Item Code" if "Item Code" in raw_df.columns else None
    if item_col:
        sub = raw_df[raw_df[item_col].astype(str).str.strip().isin(target_items)].copy()
        print("Filtered to 8 SDG 2 items shape:", sub.shape)
        print("Unique Area Codes sample:", sub["Area Code (M49)"].head(5).tolist() if "Area Code (M49)" in sub.columns else sub["Area Code"].head(5).tolist())
        # Keep country/area rows (exclude regional aggregates where Area Code >= 5000 or M49 >= 900 if present)
        if "Area Code" in sub.columns:
            ac = pd.to_numeric(sub["Area Code"], errors="coerce")
            sub = sub[ac < 5000].copy()
        sub.to_csv(csv_out, index=False, encoding="utf-8-sig")
        print("Saved filtered UN_food_security.csv shape:", sub.shape)
        if "Year" in sub.columns:
            yrs = sorted(sub["Year"].dropna().unique())
            print("Years count:", len(yrs), "First:", yrs[:3], "Last:", yrs[-3:])


def download_world_bank_data():
    print("\n--- 2. Downloading World Bank Country Metadata & Indicators ---")
    # Country metadata (ISO3, region, income level)
    c_url = "https://api.worldbank.org/v2/country?format=json&per_page=400"
    c_resp = requests.get(c_url, headers=HEADERS, timeout=30)
    c_resp.raise_for_status()
    c_json = c_resp.json()[1]
    c_rows = []
    for item in c_json:
        c_rows.append({
            "ISO3": item["id"],
            "ISO2": item["iso2Code"],
            "WB_Country": item["name"],
            "Region": item["region"]["value"],
            "Region_ID": item["region"]["id"],
            "Income_Level": item["incomeLevel"]["value"],
            "Income_ID": item["incomeLevel"]["id"],
            "Capital": item["capitalCity"],
            "Longitude": item["longitude"],
            "Latitude": item["latitude"],
        })
    c_df = pd.DataFrame(c_rows)
    c_df.to_csv(os.path.join(DATA_DIR, "wb_countries_metadata.csv"), index=False, encoding="utf-8-sig")
    print("Saved wb_countries_metadata.csv:", c_df.shape)

    indicators = {
        "NY.GDP.PCAP.CD": "GDP_per_capita_USD",
        "SP.POP.TOTL": "Population_total",
        "NV.AGR.TOTL.ZS": "Agriculture_pct_GDP",
        "SP.RUR.TOTL.ZS": "Rural_pop_pct",
        "AG.PRD.FOOD.XD": "Food_production_index",
    }

    frames = []
    for code, col_name in indicators.items():
        url = f"https://api.worldbank.org/v2/country/all/indicator/{code}?date=2000:2024&format=json&per_page=20000"
        print("Fetching WB indicator:", code, "->", col_name)
        resp = requests.get(url, headers=HEADERS, timeout=60)
        resp.raise_for_status()
        payload = resp.json()
        meta, records = payload[0], payload[1]
        print(f"  total={meta.get('total')}, pages={meta.get('pages')}")
        rows = []
        for rec in records:
            iso3 = rec.get("countryiso3code")
            if not iso3:
                continue
            rows.append({
                "ISO3": iso3,
                "WB_Country": rec["country"]["value"],
                "Year_Num": int(rec["date"]),
                "Indicator": col_name,
                "Value": rec["value"],
            })
        frames.append(pd.DataFrame(rows))

    wb_long = pd.concat(frames, ignore_index=True)
    wb_wide = wb_long.pivot_table(
        index=["ISO3", "WB_Country", "Year_Num"],
        columns="Indicator",
        values="Value",
        aggfunc="first"
    ).reset_index()
    wb_wide.columns.name = None
    wb_wide = wb_wide.merge(
        c_df[["ISO3", "Region", "Income_Level"]],
        on="ISO3",
        how="left"
    )
    # Exclude World Bank regional aggregates
    wb_countries = wb_wide[wb_wide["Region"] != "Aggregates"].copy()
    wb_path = os.path.join(DATA_DIR, "world_bank_sdg2_context.csv")
    wb_countries.to_csv(wb_path, index=False, encoding="utf-8-sig")
    print("Saved world_bank_sdg2_context.csv:", wb_countries.shape)


def download_geojson():
    print("\n--- 3. Downloading World Countries GeoJSON ---")
    url = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_110m_admin_0_countries.geojson"
    resp = requests.get(url, headers=HEADERS, timeout=60)
    resp.raise_for_status()
    geo = resp.json()
    out_path = os.path.join(DATA_DIR, "world_countries.geojson")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(geo, f)
    print("Saved world_countries.geojson, features:", len(geo.get("features", [])))
    if geo.get("features"):
        props = geo["features"][0]["properties"]
        print("Sample GeoJSON properties keys:", [k for k in props.keys() if any(x in k for x in ["NAME", "ADMIN", "ISO", "CONTINENT", "REGION"])])


if __name__ == "__main__":
    download_fao_food_security()
    download_world_bank_data()
    download_geojson()
    print("\nALL DOWNLOADS COMPLETED SUCCESSFULLY.")
