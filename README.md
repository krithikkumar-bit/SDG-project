# SDG 2 (Zero Hunger) — Merged Multi-Dataset & GeoJSON Analysis

An end-to-end data science and geospatial analysis project tracking **UN Sustainable Development Goal 2 (Zero Hunger)** by merging **FAO Food Security Indicators** with **World Bank Socioeconomic & Agricultural Context** and **Natural Earth World Countries GeoJSON** polygons.

## Key Artifacts
- **Final PDF Report (26 pages):** `SDG2_Zero_Hunger_Merged_GeoJSON_Code.pdf`
- **Executed Jupyter Notebook:** `SDG2_Zero_Hunger_Merged_GeoJSON.ipynb`
- **Merged Dataset (`4,014` rows, `169` countries):** `data/sdg2_merged_dataset.csv`
- **Enriched Spatial Layer:** `data/sdg2_latest_geo.geojson`

## Datasets Integrated
1. **Dataset 1 — FAO Suite of Food Security Indicators (`data/UN_food_security.csv`):**
   - 204 countries/areas across 24 overlapping 3-year periods (`2000-2002` to `2023-2025`), covering 8 SDG 2.1.1 (Prevalence of Undernourishment) and SDG 2.1.2 (Severe Food Insecurity, FIES) indicators.
2. **Dataset 2 — World Bank Socioeconomic & Agricultural Context (`data/world_bank_sdg2_context.csv`):**
   - 217 economies (`2000–2024`) covering GDP per capita (USD), total population, agriculture % of GDP, rural population %, food production index, World Bank region, and income level.
   - Merged on standardized `["ISO3", "Mid_Year"]` keys (`4,063` of `4,087` wide rows matched with World Bank metadata).
3. **Geospatial Layer — Natural Earth World Countries GeoJSON (`data/world_countries.geojson`):**
   - 177 country polygons standardized via `ISO_A3_EH`, mapping `154` countries with `2023-2025` undernourishment rates and `153` countries with long-term (`2000-2002` to `2023-2025`) change.

## Reproducing the Pipeline
```bash
python scripts/fetch_data.py
python scripts/build_notebook_and_run.py
python scripts/generate_pdf.py
```

## Project Structure
- `data/` — Cleaned FAO CSV, World Bank CSV, merged CSV, and GeoJSON layers
- `figures/` — High-DPI charts and GeoJSON choropleth maps
- `scripts/` — Data ingestion, notebook execution, and PDF generation scripts
- `SDG2_Zero_Hunger_Merged_GeoJSON.ipynb` — Executed notebook with saved outputs
- `SDG2_Zero_Hunger_Merged_GeoJSON_Code.pdf` — Notebook export PDF report
