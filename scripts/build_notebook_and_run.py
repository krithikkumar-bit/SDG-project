import contextlib
import io
import json
import os
import textwrap
import base64
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
FIG_DIR = os.path.join(BASE_DIR, "figures")
os.makedirs(FIG_DIR, exist_ok=True)
os.environ["MPLCONFIGDIR"] = os.path.join(BASE_DIR, ".mplconfig")
os.makedirs(os.environ["MPLCONFIGDIR"], exist_ok=True)
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# Define notebook sections and cells cleanly.
# Each entry: dict(part=..., title=..., code=..., fig=optional filename)
CELLS = [
    # ---------------- PART 1 ----------------
    {
        "part": "Part 1 - Load and Understand Dataset 1 (FAO), Dataset 2 (World Bank) and GeoJSON",
        "title": "1. Import required libraries",
        "code": textwrap.dedent("""\
            # 1. Import required libraries
            import numpy as np
            import pandas as pd
            import matplotlib.pyplot as plt
            import seaborn as sns
            import geopandas as gpd
            from matplotlib.gridspec import GridSpec

            sns.set_theme(style="whitegrid")
            pd.set_option("display.width", 96)
            pd.set_option("display.max_columns", 20)
            pd.set_option("display.max_colwidth", 110)
            import textwrap
            print("Libraries imported successfully.")
        """),
    },
    {
        "part": "Part 1 - Load and Understand Dataset 1 (FAO), Dataset 2 (World Bank) and GeoJSON",
        "title": "2. Load Dataset 1: FAO Food Security Indicators (UN_food_security.csv)",
        "code": textwrap.dedent("""\
            # 2. Load Dataset 1: FAO Food Security Indicators (SDG 2)
            df = pd.read_csv("data/UN_food_security.csv", encoding="utf-8-sig")
            print("Dataset 1 Shape:", df.shape)
            print("\\nDataset 1 Column Names:")
            print(textwrap.fill(str(df.columns.tolist()), width=96))
            print("\\nFirst Five Records:")
            print(df[["Area", "Item", "Year", "Unit", "Value", "Flag"]].head().to_string())
        """),
    },
    {
        "part": "Part 1 - Load and Understand Dataset 1 (FAO), Dataset 2 (World Bank) and GeoJSON",
        "title": "3. Inspect Dataset 1 schema and SDG 2 indicators",
        "code": textwrap.dedent("""\
            # 3. Inspect Dataset 1 schema and food-security indicators
            indicator_table = df.groupby("Item Code")["Item"].first()
            print("Indicators available (Item Code -> Item):")
            print(indicator_table.to_string())
            print("\\nNumber of countries/areas:", df["Area"].nunique())
            print("Number of 3-year periods:", df["Year"].nunique())
            print("First period:", df["Year"].min(), "| Last period:", df["Year"].max())
        """),
    },
    {
        "part": "Part 1 - Load and Understand Dataset 1 (FAO), Dataset 2 (World Bank) and GeoJSON",
        "title": "4. Load Dataset 2: World Bank Socioeconomic & Agricultural Indicators",
        "code": textwrap.dedent("""\
            # 4. Load Dataset 2: World Bank Socioeconomic & Agricultural Context
            wb = pd.read_csv("data/world_bank_sdg2_context.csv", encoding="utf-8-sig")
            wb_meta = pd.read_csv("data/wb_countries_metadata.csv", encoding="utf-8-sig")
            print("Dataset 2 Shape:", wb.shape)
            print("\\nDataset 2 Column Names:")
            print(textwrap.fill(str(wb.columns.tolist()), width=96))
            print("Unique WB Countries:", wb["ISO3"].nunique(), "| Years:", int(wb["Year_Num"].min()), "-", int(wb["Year_Num"].max()))
            print("\\nFirst Five Records (2024 snapshot):")
            print(wb[wb["Year_Num"] == 2024][["ISO3", "WB_Country", "Income_Level", "GDP_per_capita_USD", "Agriculture_pct_GDP", "Rural_pop_pct"]].head().to_string())
        """),
    },
    {
        "part": "Part 1 - Load and Understand Dataset 1 (FAO), Dataset 2 (World Bank) and GeoJSON",
        "title": "5. Load Geospatial Layer: World Countries GeoJSON",
        "code": textwrap.dedent("""\
            # 5. Load World Countries GeoJSON using GeoPandas
            world_geo = gpd.read_file("data/world_countries.geojson")
            print("GeoJSON Shape:", world_geo.shape)
            print("Coordinate Reference System (CRS):", world_geo.crs)
            print("Geometry Types:", world_geo.geometry.geom_type.value_counts().to_dict())
            print("\\nSample GeoJSON Attributes:")
            print(world_geo[["ADMIN", "NAME", "ISO_A3_EH", "ISO_N3_EH", "CONTINENT", "REGION_WB"]].head(6).to_string())
        """),
    },

    # ---------------- PART 2 ----------------
    {
        "part": "Part 2 - Clean, Reshape and Merge the Two Datasets",
        "title": "1. Clean Dataset 1 text columns, censored values and period years",
        "code": textwrap.dedent("""\
            # 1. Clean text columns, handle censored values ("<2.5", "<0.5", "<0.1"), and extract years
            text_columns = ["Area", "Item", "Item Code", "Year", "Value", "Flag"]
            for col in text_columns:
                df[col] = df[col].astype(str).str.strip().replace("nan", np.nan)

            censored = df["Value"].str.startswith("<", na=False)
            print("Censored values reported as '<x':", int(censored.sum()))
            print(df.loc[censored, "Value"].value_counts().to_string())

            df["Censored"] = censored
            df["Value_Num"] = pd.to_numeric(df["Value"].str.replace("<", "", regex=False), errors="coerce")
            df["Start_Year"] = df["Year"].str[:4].astype(int)
            df["Mid_Year"] = df["Start_Year"] + 1

            # Remove duplicate rows and overlapping "China, mainland" (already included in "China")
            df_clean = df.drop_duplicates().copy()
            df_clean = df_clean[df_clean["Area"] != "China, mainland"].copy()
            print("\\nDataset 1 Shape After Removing Overlapping Area:", df_clean.shape)
        """),
    },
    {
        "part": "Part 2 - Clean, Reshape and Merge the Two Datasets",
        "title": "2. Reshape Dataset 1 from long format to country-period wide format",
        "code": textwrap.dedent("""\
            # 2. Reshape Dataset 1 from long format to one row per country and 3-year period
            indicator_names = {
                "210041": "Undernourishment_pct",
                "210011": "Undernourished_million",
                "210401": "SevereFI_Total_pct",
                "210401M": "SevereFI_Male_pct",
                "210401F": "SevereFI_Female_pct",
                "210071": "SevereFI_Total_million",
                "210071M": "SevereFI_Male_million",
                "210071F": "SevereFI_Female_million",
            }
            df_clean["Indicator"] = df_clean["Item Code"].map(indicator_names)
            df_clean["M49_str"] = df_clean["Area Code (M49)"].astype(int).astype(str).str.zfill(3)

            food_wide = df_clean.pivot_table(
                index=["Area", "M49_str", "Year", "Mid_Year"],
                columns="Indicator",
                values="Value_Num",
                aggfunc="first"
            ).reset_index()
            food_wide.columns.name = None

            pou_censored = df_clean[
                (df_clean["Indicator"] == "Undernourishment_pct") & df_clean["Censored"]
            ][["Area", "Year"]].assign(PoU_Censored=True)
            food_wide = food_wide.merge(pou_censored, on=["Area", "Year"], how="left")
            food_wide["PoU_Censored"] = food_wide["PoU_Censored"].eq(True)

            print("Wide Dataset 1 Shape:", food_wide.shape)
            print(food_wide[["Area", "M49_str", "Year", "Mid_Year", "Undernourishment_pct", "Undernourished_million", "SevereFI_Total_pct"]].head().to_string())
        """),
    },
    {
        "part": "Part 2 - Clean, Reshape and Merge the Two Datasets",
        "title": "3. Standardize UN M49 -> ISO-3 country keys across active FAO areas",
        "code": textwrap.dedent("""\
            # 3. Map FAO UN M49 codes to standardized ISO-3 codes (including China M49 159 -> CHN & island states)
            geo_key = world_geo[["ISO_N3_EH", "ISO_A3_EH"]].drop_duplicates().copy()
            geo_key["M49_str"] = geo_key["ISO_N3_EH"].astype(str).str.zfill(3)
            m49_to_iso3 = dict(zip(geo_key["M49_str"], geo_key["ISO_A3_EH"]))
            m49_to_iso3.pop("-99", None)

            extra_m49_to_iso3 = {
                "016": "ASM", "020": "AND", "028": "ATG", "048": "BHR", "052": "BRB",
                "060": "BMU", "132": "CPV", "159": "CHN", "344": "HKG", "446": "MAC",
                "174": "COM", "184": "COK", "212": "DMA", "258": "PYF", "308": "GRD",
                "296": "KIR", "462": "MDV", "470": "MLT", "584": "MHL", "480": "MUS",
                "583": "FSM", "520": "NRU", "570": "NIU", "585": "PLW", "659": "KNA",
                "662": "LCA", "670": "VCT", "882": "WSM", "678": "STP", "690": "SYC",
                "702": "SGP", "772": "TKL", "776": "TON", "798": "TUV",
            }
            m49_to_iso3.update(extra_m49_to_iso3)

            food_wide["ISO3"] = food_wide["M49_str"].map(m49_to_iso3)
            print("Total unique areas in food_wide:", food_wide["Area"].nunique())
            print("Areas successfully assigned ISO3:", food_wide["ISO3"].notna().all(), "| Unique ISO3:", food_wide["ISO3"].nunique())
        """),
    },
    {
        "part": "Part 2 - Clean, Reshape and Merge the Two Datasets",
        "title": "4. Merge Dataset 1 (FAO) and Dataset 2 (World Bank) on [ISO3, Mid_Year]",
        "code": textwrap.dedent("""\
            # 4. Merge FAO food security dataset with World Bank socioeconomic & agricultural indicators
            wb_merge = wb[[
                "ISO3", "Year_Num", "GDP_per_capita_USD", "Population_total",
                "Agriculture_pct_GDP", "Rural_pop_pct", "Food_production_index"
            ]].copy()

            merged_df = food_wide.merge(
                wb_merge,
                left_on=["ISO3", "Mid_Year"],
                right_on=["ISO3", "Year_Num"],
                how="left"
            ).drop(columns=["Year_Num"])

            # Attach World Bank Region & Income_Level by ISO3
            wb_country_attrs = wb_meta[wb_meta["Region"] != "Aggregates"][["ISO3", "Region", "Income_Level"]].drop_duplicates()
            merged_df = merged_df.merge(wb_country_attrs, on="ISO3", how="left")

            print("Merged Dataset Shape:", merged_df.shape)
            print("Rows matched with World Bank metadata:", int(merged_df["Region"].notna().sum()), "of", len(merged_df))
            print("Rows matched with GDP per Capita:", int(merged_df["GDP_per_capita_USD"].notna().sum()))
            unmatched_areas = merged_df.loc[merged_df["Region"].isna(), "Area"].unique().tolist()
            print("Areas in food_wide not in World Bank WDI:", unmatched_areas)
        """),
    },
    {
        "part": "Part 2 - Clean, Reshape and Merge the Two Datasets",
        "title": "5. Filter core SDG 2.1.1 rows, engineer features and save merged CSV",
        "code": textwrap.dedent("""\
            # 5. Keep rows reporting core SDG 2.1.1 indicator and engineer merged socioeconomic features
            food_columns = [
                "Undernourishment_pct", "Undernourished_million",
                "SevereFI_Total_pct", "SevereFI_Male_pct", "SevereFI_Female_pct"
            ]
            wb_columns = [
                "GDP_per_capita_USD", "Population_million",
                "Agriculture_pct_GDP", "Rural_pop_pct", "Food_production_index"
            ]

            merged_clean = merged_df.dropna(subset=["Undernourishment_pct"]).copy()
            merged_clean["Population_million"] = merged_clean["Population_total"] / 1e6
            merged_clean["Log_GDP_per_capita"] = np.log10(merged_clean["GDP_per_capita_USD"].replace(0, np.nan))

            tier_bins = [0, 5, 15, 25, 100]
            tier_labels = ["Low (<5%)", "Moderate (5-15%)", "High (15-25%)", "Very High (>=25%)"]
            merged_clean["Hunger_Tier"] = pd.cut(
                merged_clean["Undernourishment_pct"], bins=tier_bins, labels=tier_labels, right=False
            )

            income_order = ["Low income", "Lower middle income", "Upper middle income", "High income"]
            merged_clean["Income_Level"] = pd.Categorical(merged_clean["Income_Level"], categories=income_order, ordered=True)

            merged_clean.to_csv("data/sdg2_merged_dataset.csv", index=False, encoding="utf-8-sig")
            print("Rows Before Cleaning:", len(merged_df), "| Rows After Filtering PoU:", len(merged_clean))
            print("Countries with PoU data:", merged_clean["Area"].nunique())
            print("Saved merged dataset to data/sdg2_merged_dataset.csv")
            print("\\nMissing Values in Merged Dataset (after PoU filter):")
            print(merged_clean[food_columns + wb_columns].isnull().sum().to_string())
        """),
    },

    # ---------------- PART 3 ----------------
    {
        "part": "Part 3 - Descriptive Statistics (Food Security & Merged Context)",
        "title": "1. Mean, Median, Mode, Variance & Std Dev of Food Security Indicators",
        "code": textwrap.dedent("""\
            # 1. Descriptive statistics for the 5 core food security columns
            food_data = merged_clean[food_columns]
            stats_summary = pd.DataFrame({
                "Mean": food_data.mean(),
                "Median": food_data.median(),
                "Mode": food_data.mode().iloc[0],
                "Variance": food_data.var(ddof=0),
                "Std_Dev": food_data.std(ddof=0),
                "Count": food_data.count()
            }).round(3)
            print("----- FOOD SECURITY DESCRIPTIVE STATISTICS -----")
            print(stats_summary.to_string())
            print("\\nMost frequent Undernourishment_pct values (2.5 is the <2.5% reporting limit):")
            print(merged_clean["Undernourishment_pct"].value_counts().head(3).to_string())
        """),
    },
    {
        "part": "Part 3 - Descriptive Statistics (Food Security & Merged Context)",
        "title": "2. Descriptive statistics of merged World Bank indicators",
        "code": textwrap.dedent("""\
            # 2. Descriptive statistics for merged World Bank socioeconomic & agricultural columns
            print("----- MERGED WORLD BANK CONTEXT STATISTICS -----")
            print(merged_clean[wb_columns].describe().round(2).T.to_string())
        """),
    },
    {
        "part": "Part 3 - Descriptive Statistics (Food Security & Merged Context)",
        "title": "3. Merged summary grouped by World Bank Income Level",
        "code": textwrap.dedent("""\
            # 3. Average food security and socioeconomic indicators by World Bank Income Level (all periods)
            income_summary = merged_clean.groupby("Income_Level", observed=True)[
                ["Undernourishment_pct", "SevereFI_Total_pct", "GDP_per_capita_USD", "Agriculture_pct_GDP", "Rural_pop_pct"]
            ].mean().round(2)
            print("----- AVERAGE INDICATORS BY WORLD BANK INCOME LEVEL -----")
            print(income_summary.to_string())
        """),
    },

    # ---------------- PART 4 ----------------
    {
        "part": "Part 4 - Filtering, Hunger Tiers, Temporal Trends & Merged Profiles",
        "title": "1. Merged socioeconomic profile by Hunger Tier",
        "code": textwrap.dedent("""\
            # 1. Compare food security and merged economic/agrarian metrics across Hunger Tiers
            tier_counts_all = merged_clean["Hunger_Tier"].value_counts().sort_index()
            print("Country-Period Counts by Hunger Tier (all years):")
            print(tier_counts_all.to_string())

            avg_by_tier = merged_clean.groupby("Hunger_Tier", observed=True)[
                ["Undernourishment_pct", "SevereFI_Total_pct", "GDP_per_capita_USD", "Agriculture_pct_GDP", "Rural_pop_pct", "Food_production_index"]
            ].mean().round(2)
            print("\\n----- AVERAGE MERGED MEASUREMENTS BY HUNGER TIER -----")
            print(avg_by_tier.to_string())
        """),
    },
    {
        "part": "Part 4 - Filtering, Hunger Tiers, Temporal Trends & Merged Profiles",
        "title": "2. Latest period (2023-2025) snapshot & Top 10 highest-burden countries",
        "code": textwrap.dedent("""\
            # 2. Filter most recent period (2023-2025, Mid_Year=2024) and inspect Top 10 countries
            latest_period = "2023-2025"
            latest = merged_clean[merged_clean["Year"] == latest_period].copy()
            print("Countries with PoU data in", latest_period, ":", len(latest))

            tier_counts = latest["Hunger_Tier"].value_counts().sort_index()
            print("\\n----- COUNTRIES BY HUNGER TIER (2023-2025) -----")
            print(tier_counts.to_string())

            very_high = sorted(latest.loc[latest["Hunger_Tier"] == "Very High (>=25%)", "Area"].tolist())
            print("\\nVery High tier countries (" + str(len(very_high)) + "):")
            print(textwrap.fill(", ".join(very_high), width=96))

            top10 = latest.nlargest(10, "Undernourishment_pct")[[
                "Area", "Region", "Income_Level", "Undernourishment_pct",
                "Undernourished_million", "GDP_per_capita_USD", "Agriculture_pct_GDP"
            ]]
            print("\\n----- TOP 10 COUNTRIES BY UNDERNOURISHMENT (%) IN 2023-2025 -----")
            print(top10.round(2))
        """),
    },
    {
        "part": "Part 4 - Filtering, Hunger Tiers, Temporal Trends & Merged Profiles",
        "title": "3. India merged trajectory (2000-2002 to 2023-2025)",
        "code": textwrap.dedent("""\
            # 3. Filter records for India across both merged datasets
            india = merged_clean[merged_clean["Area"] == "India"].sort_values("Mid_Year")
            print("Number of India Records:", len(india))
            print(india[[
                "Year", "Undernourishment_pct", "Undernourished_million",
                "GDP_per_capita_USD", "Agriculture_pct_GDP", "Rural_pop_pct"
            ]].round(2).to_string(index=False))
        """),
    },
    {
        "part": "Part 4 - Filtering, Hunger Tiers, Temporal Trends & Merged Profiles",
        "title": "4. Year-wise statistics & consistent-cohort undernourished people",
        "code": textwrap.dedent("""\
            # 4. Year-wise statistics and consistent-cohort undernourished population
            year_stats = merged_clean.groupby("Year")["Undernourishment_pct"].agg(
                ["count", "mean", "median", "max"]
            ).round(2)
            print("----- YEAR-WISE UNDERNOURISHMENT (%) -----")
            print(year_stats.to_string())

            number_wide = merged_clean.pivot(index="Area", columns="Year", values="Undernourished_million")
            consistent = number_wide.dropna()
            people_by_period = consistent.sum().round(1).to_frame("Total_Undernourished_million")
            people_by_period.insert(0, "Countries", len(consistent))
            print("\\nConsistent countries with reported number in every period:", len(consistent),
                  "| Left out:", number_wide.shape[0] - len(consistent))
            print(people_by_period.iloc[[0, 3, 12, 17, 20, 21, 23]].to_string())
            print("Peak consistent period:", people_by_period["Total_Undernourished_million"].idxmax(), people_by_period["Total_Undernourished_million"].max())
            print("Min consistent period:", people_by_period["Total_Undernourished_million"].idxmin(), people_by_period["Total_Undernourished_million"].min())
        """),
    },
    {
        "part": "Part 4 - Filtering, Hunger Tiers, Temporal Trends & Merged Profiles",
        "title": "5. Long-run change (2000-2002 to 2023-2025) & Gender gap (2023-2025)",
        "code": textwrap.dedent("""\
            # 5. Long-run PoU change (2000-2002 to 2023-2025) and gender comparison in Severe Food Insecurity
            pou_wide = merged_clean.pivot(index="Area", columns="Year", values="Undernourishment_pct")
            change = (pou_wide["2023-2025"] - pou_wide["2000-2002"]).dropna().sort_values()
            print("Countries with data in both 2000-2002 and 2023-2025:", len(change))
            print("Improved (<0):", int((change < 0).sum()), "| Worsened (>0):", int((change > 0).sum()),
                  "| Unchanged:", int((change == 0).sum()))
            print("\\nLargest Improvements (percentage points):")
            print(change.head(5).round(1).to_string())
            print("\\nLargest Increases (percentage points):")
            print(change.tail(5)[::-1].round(1).to_string())

            gender = latest.dropna(subset=["SevereFI_Male_pct", "SevereFI_Female_pct"]).copy()
            gender["Gap"] = gender["SevereFI_Female_pct"] - gender["SevereFI_Male_pct"]
            print("\\nGender Severe FI (2023-2025) - Countries with both values:", len(gender))
            print("Mean Male (%):", round(gender["SevereFI_Male_pct"].mean(), 2),
                  "| Mean Female (%):", round(gender["SevereFI_Female_pct"].mean(), 2),
                  "| Women higher in:", int((gender["Gap"] > 0).sum()), "countries")
            print("\\nTop 5 Female-minus-Male Gaps (percentage points):")
            print(gender.nlargest(5, "Gap")[["Area", "SevereFI_Male_pct", "SevereFI_Female_pct", "Gap"]].round(1).to_string(index=False))
        """),
    },

    # ---------------- PART 5: GEOJSON ----------------
    {
        "part": "Part 5 - GeoJSON Spatial Merge & Geospatial Choropleth Maps",
        "title": "1. Merge World Countries GeoJSON with the Merged SDG 2 Dataset",
        "code": textwrap.dedent("""\
            # 1. Standardize GeoJSON ISO-3 keys and merge with latest SDG 2 + World Bank dataset
            world_map = world_geo[~world_geo["ISO_A3_EH"].isin(["ATA", "ATF"])].copy()
            world_map["ISO3"] = world_map["ISO_A3_EH"].astype(str)

            # Merge latest period (2023-2025) metrics onto GeoJSON polygons
            geo_latest = world_map.merge(latest, on="ISO3", how="left")

            # Also attach 2000-2002 to 2023-2025 long-run change onto GeoJSON polygons
            iso_change = (
                merged_clean[merged_clean["Year"].isin(["2000-2002", "2023-2025"])]
                .pivot(index="ISO3", columns="Year", values="Undernourishment_pct")
            )
            iso_change["PoU_Change_00_25"] = iso_change["2023-2025"] - iso_change["2000-2002"]
            geo_latest = geo_latest.merge(iso_change[["PoU_Change_00_25"]], on="ISO3", how="left")

            # Save enriched GeoJSON
            geo_export_cols = [
                "ADMIN", "NAME", "ISO3", "CONTINENT", "REGION_WB",
                "Undernourishment_pct", "Undernourished_million", "SevereFI_Total_pct",
                "GDP_per_capita_USD", "Agriculture_pct_GDP", "Rural_pop_pct",
                "PoU_Change_00_25", "geometry"
            ]
            geo_latest[geo_export_cols].to_file("data/sdg2_latest_geo.geojson", driver="GeoJSON")

            print("Mappable GeoJSON polygons (excl. Antarctica/ATF):", len(geo_latest))
            print("Polygons matched with Undernourishment_pct (2023-2025):", int(geo_latest["Undernourishment_pct"].notna().sum()))
            print("Polygons matched with SevereFI_Total_pct (2023-2025):", int(geo_latest["SevereFI_Total_pct"].notna().sum()))
            print("Polygons matched with GDP_per_capita_USD (2024):", int(geo_latest["GDP_per_capita_USD"].notna().sum()))
            print("Polygons matched with PoU_Change_00_25:", int(geo_latest["PoU_Change_00_25"].notna().sum()))
            print("Saved enriched spatial layer to data/sdg2_latest_geo.geojson")
        """),
    },
    {
        "part": "Part 5 - GeoJSON Spatial Merge & Geospatial Choropleth Maps",
        "title": "2. GeoJSON Choropleth Map 1: Global Prevalence of Undernourishment (2023-2025)",
        "code": textwrap.dedent("""\
            # 2. Global Choropleth Map of Prevalence of Undernourishment (2023-2025)
            fig, ax = plt.subplots(figsize=(13, 6.2))
            geo_latest.plot(
                column="Undernourishment_pct",
                cmap="YlOrRd",
                linewidth=0.4,
                edgecolor="#555555",
                legend=True,
                legend_kwds={
                    "label": "Prevalence of Undernourishment (%)",
                    "orientation": "horizontal",
                    "shrink": 0.6,
                    "pad": 0.04
                },
                missing_kwds={"color": "#e5e7eb", "edgecolor": "#bbbbbb", "hatch": "///", "label": "No FAO Data"},
                ax=ax
            )
            ax.set_title("Global Prevalence of Undernourishment (2023-2025) — GeoJSON Choropleth", fontsize=13, fontweight="bold")
            ax.set_axis_off()
            plt.tight_layout()
            plt.savefig("figures/map1_global_pou.png", dpi=240, bbox_inches="tight")
            plt.close()
        """),
        "fig": "figures/map1_global_pou.png",
    },
    {
        "part": "Part 5 - GeoJSON Spatial Merge & Geospatial Choropleth Maps",
        "title": "3. GeoJSON Choropleth Map 2: Global Severe Food Insecurity (2023-2025)",
        "code": textwrap.dedent("""\
            # 3. Global Choropleth Map of Severe Food Insecurity (FIES, 2023-2025)
            fig, ax = plt.subplots(figsize=(13, 6.2))
            geo_latest.plot(
                column="SevereFI_Total_pct",
                cmap="OrRd",
                linewidth=0.4,
                edgecolor="#555555",
                legend=True,
                legend_kwds={
                    "label": "Prevalence of Severe Food Insecurity (%)",
                    "orientation": "horizontal",
                    "shrink": 0.6,
                    "pad": 0.04
                },
                missing_kwds={"color": "#e5e7eb", "edgecolor": "#bbbbbb", "hatch": "///", "label": "No FIES Data"},
                ax=ax
            )
            ax.set_title("Global Severe Food Insecurity (SDG 2.1.2, 2023-2025) — GeoJSON Choropleth", fontsize=13, fontweight="bold")
            ax=ax.set_axis_off()
            plt.tight_layout()
            plt.savefig("figures/map2_global_severefi.png", dpi=240, bbox_inches="tight")
            plt.close()
        """),
        "fig": "figures/map2_global_severefi.png",
    },
    {
        "part": "Part 5 - GeoJSON Spatial Merge & Geospatial Choropleth Maps",
        "title": "4. Dual GeoJSON Map: Hunger vs Economic Context (PoU vs Log GDP per Capita)",
        "code": textwrap.dedent("""\
            # 4. Side-by-side GeoJSON maps comparing Undernourishment (%) and GDP per Capita (Log10 USD)
            fig, axes = plt.subplots(1, 2, figsize=(14, 5.2))

            geo_latest.plot(
                column="Undernourishment_pct",
                cmap="YlOrRd",
                linewidth=0.35,
                edgecolor="#555555",
                legend=True,
                legend_kwds={"label": "Undernourishment (%)", "orientation": "horizontal", "shrink": 0.75, "pad": 0.05},
                missing_kwds={"color": "#e5e7eb"},
                ax=axes[0]
            )
            axes[0].set_title("FAO SDG 2.1.1: Undernourishment (2023-2025)", fontsize=11, fontweight="bold")
            axes[0].set_axis_off()

            geo_latest.plot(
                column="Log_GDP_per_capita",
                cmap="YlGnBu",
                linewidth=0.35,
                edgecolor="#555555",
                legend=True,
                legend_kwds={"label": "Log10 GDP per Capita (USD, 2024)", "orientation": "horizontal", "shrink": 0.75, "pad": 0.05},
                missing_kwds={"color": "#e5e7eb"},
                ax=axes[1]
            )
            axes[1].set_title("World Bank: Log10 GDP per Capita (2024)", fontsize=11, fontweight="bold")
            axes[1].set_axis_off()

            fig.suptitle("Merged Spatial Comparison: Hunger vs Economic Prosperity", fontsize=13, fontweight="bold", y=0.96)
            plt.tight_layout(rect=[0, 0, 1, 0.93])
            plt.savefig("figures/map3_dual_pou_gdp.png", dpi=240, bbox_inches="tight")
            plt.close()
        """),
        "fig": "figures/map3_dual_pou_gdp.png",
    },
    {
        "part": "Part 5 - GeoJSON Spatial Merge & Geospatial Choropleth Maps",
        "title": "5. GeoJSON Diverging Map: Long-Term Hunger Change (2000-2002 to 2023-2025)",
        "code": textwrap.dedent("""\
            # 5. Diverging GeoJSON Map of Undernourishment Change (percentage points, 2000-2002 to 2023-2025)
            from matplotlib.colors import TwoSlopeNorm
            fig, ax = plt.subplots(figsize=(13, 6.2))
            norm = TwoSlopeNorm(vmin=-45, vcenter=0, vmax=35)
            geo_latest.plot(
                column="PoU_Change_00_25",
                cmap="RdYlGn_r",
                norm=norm,
                linewidth=0.4,
                edgecolor="#555555",
                legend=True,
                legend_kwds={
                    "label": "Change in Undernourishment (percentage points: Green = Improved, Red = Worsened)",
                    "orientation": "horizontal",
                    "shrink": 0.65,
                    "pad": 0.04
                },
                missing_kwds={"color": "#e5e7eb", "edgecolor": "#bbbbbb"},
                ax=ax
            )
            ax.set_title("Long-Term Change in Undernourishment (2000-2002 to 2023-2025) — GeoJSON Map", fontsize=13, fontweight="bold")
            ax.set_axis_off()
            plt.tight_layout()
            plt.savefig("figures/map4_global_change.png", dpi=240, bbox_inches="tight")
            plt.close()
        """),
        "fig": "figures/map4_global_change.png",
    },
    {
        "part": "Part 5 - GeoJSON Spatial Merge & Geospatial Choropleth Maps",
        "title": "6. GeoJSON Regional Focus Map: Africa & Asia Hunger Hotspots (with Labels)",
        "code": textwrap.dedent("""\
            # 6. Zoomed GeoJSON map of Africa, Middle East & South Asia with top high-burden country labels
            fig, ax = plt.subplots(figsize=(11, 7.2))
            geo_latest.plot(
                column="Undernourishment_pct",
                cmap="YlOrRd",
                linewidth=0.5,
                edgecolor="#444444",
                legend=True,
                legend_kwds={"label": "Undernourishment (%, 2023-2025)", "shrink": 0.72},
                missing_kwds={"color": "#e5e7eb", "edgecolor": "#bbbbbb"},
                ax=ax
            )
            ax.set_xlim(-20, 95)
            ax.set_ylim(-36, 40)

            hotspots = geo_latest[
                (geo_latest["Undernourishment_pct"] >= 28)
                | (geo_latest["ISO3"] == "IND")
            ].copy()
            # Compute representative interior points for accurate non-ocean label placement
            pts = hotspots.geometry.representative_point()
            for idx, row in hotspots.iterrows():
                px, py = pts.loc[idx].x, pts.loc[idx].y
                if -20 <= px <= 95 and -36 <= py <= 40:
                    label = f"{row['NAME']}\\n({row['Undernourishment_pct']:.1f}%)"
                    ax.annotate(
                        label, xy=(px, py), ha="center", va="center",
                        fontsize=6.8, fontweight="bold", color="#111827",
                        bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="none", alpha=0.72)
                    )

            ax.set_title("Regional GeoJSON Focus: Africa, Middle East & South Asia Hotspots (2023-2025)", fontsize=12.5, fontweight="bold")
            ax.set_xlabel("Longitude")
            ax.set_ylabel("Latitude")
            plt.tight_layout()
            plt.savefig("figures/map5_regional_hotspots.png", dpi=240, bbox_inches="tight")
            plt.close()
        """),
        "fig": "figures/map5_regional_hotspots.png",
    },
    {
        "part": "Part 5 - GeoJSON Spatial Merge & Geospatial Choropleth Maps",
        "title": "7. GeoJSON Continent Summary Table & Agriculture vs Hunger Regional Chart",
        "code": textwrap.dedent("""\
            # 7. Aggregate merged spatial metrics by GeoJSON CONTINENT
            continent_stats = geo_latest.dropna(subset=["Undernourishment_pct"]).groupby("CONTINENT")[[
                "Undernourishment_pct", "SevereFI_Total_pct", "GDP_per_capita_USD", "Agriculture_pct_GDP"
            ]].agg(["count", "mean"]).round(2)
            print("----- GEOJSON CONTINENT AGGREGATION (2023-2025) -----")
            print(continent_stats.to_string())

            cont_plot = (
                geo_latest.dropna(subset=["Undernourishment_pct"])
                .groupby("CONTINENT")[["Undernourishment_pct", "Agriculture_pct_GDP"]]
                .mean()
                .sort_values("Undernourishment_pct", ascending=False)
                .reset_index()
            )
            fig, ax = plt.subplots(figsize=(9, 4.6))
            x = np.arange(len(cont_plot))
            w = 0.36
            ax.bar(x - w/2, cont_plot["Undernourishment_pct"], width=w, label="Mean Undernourishment (%)", color="#dc2626")
            ax.bar(x + w/2, cont_plot["Agriculture_pct_GDP"], width=w, label="Mean Agriculture % of GDP", color="#2563eb")
            ax.set_xticks(x)
            ax.set_xticklabels(cont_plot["CONTINENT"], rotation=15)
            ax.set_ylabel("Percentage (%)")
            ax.set_title("GeoJSON Continent Averages: Undernourishment vs Agriculture Share of GDP (2023-2025)")
            ax.legend()
            plt.tight_layout()
            plt.savefig("figures/geo_continent_comparison.png", dpi=220)
            plt.close()
        """),
        "fig": "figures/geo_continent_comparison.png",
    },

    # ---------------- PART 6 ----------------
    {
        "part": "Part 6 - Line Charts, Income-Group Trends and Merged Dashboard",
        "title": "1. Line chart: Global Mean & Median Undernourishment Over Time",
        "code": textwrap.dedent("""\
            # 1. Line chart: global mean and median undernourishment over time (2000-2002 to 2023-2025)
            plt.figure(figsize=(10, 4.6))
            plt.plot(year_stats.index, year_stats["mean"], marker="o", label="Mean of all countries")
            plt.plot(year_stats.index, year_stats["median"], marker="s", label="Median of all countries")
            plt.title("Prevalence of Undernourishment Over Time (2000-2002 to 2023-2025)")
            plt.xlabel("3-Year Period")
            plt.ylabel("Undernourishment (%)")
            plt.xticks(rotation=60, fontsize=8)
            plt.legend()
            plt.grid(True, alpha=0.5)
            plt.tight_layout()
            plt.savefig("figures/line1_pou_over_time.png", dpi=220)
            plt.close()
        """),
        "fig": "figures/line1_pou_over_time.png",
    },
    {
        "part": "Part 6 - Line Charts, Income-Group Trends and Merged Dashboard",
        "title": "2. Line chart: Undernourishment Trajectory by World Bank Income Level",
        "code": textwrap.dedent("""\
            # 2. Merged insight: Mean Undernourishment trajectory grouped by World Bank Income_Level
            income_trends = (
                merged_clean.dropna(subset=["Income_Level"])
                .groupby(["Year", "Income_Level"], observed=True)["Undernourishment_pct"]
                .mean()
                .unstack()
            )
            plt.figure(figsize=(10, 4.8))
            for col in income_trends.columns:
                plt.plot(income_trends.index, income_trends[col], marker="o", markersize=4, label=col)
            plt.title("Undernourishment Trajectory by World Bank Income Level (Merged Dataset)")
            plt.xlabel("3-Year Period")
            plt.ylabel("Mean Undernourishment (%)")
            plt.ylim(0, 36)
            plt.xticks(rotation=60, fontsize=8)
            plt.legend(title="World Bank Income Level", loc="upper right", ncol=2, framealpha=0.95, fontsize=8.5)
            plt.grid(True, alpha=0.5)
            plt.tight_layout()
            plt.savefig("figures/line2_pou_by_income.png", dpi=220)
            plt.close()
        """),
        "fig": "figures/line2_pou_by_income.png",
    },
    {
        "part": "Part 6 - Line Charts, Income-Group Trends and Merged Dashboard",
        "title": "3. Line chart: Consistent Cohort Undernourished People & India Dual-Axis",
        "code": textwrap.dedent("""\
            # 3. Left: Consistent-cohort undernourished population; Right: India PoU vs GDP per Capita
            fig, axes = plt.subplots(1, 2, figsize=(13, 4.5))

            axes[0].plot(people_by_period.index, people_by_period["Total_Undernourished_million"],
                         marker="o", markersize=4, color="darkred", label="Total (same countries)")
            axes[0].set_title("Undernourished People (Consistent " + str(len(consistent)) + " Countries)")
            axes[0].set_xlabel("3-Year Period")
            axes[0].set_ylabel("People Undernourished (million)")
            axes[0].tick_params(axis="x", rotation=65, labelsize=7)
            axes[0].grid(True, alpha=0.5)
            axes[0].legend()

            ax_r = axes[1].twinx()
            l1 = axes[1].plot(india["Year"], india["Undernourishment_pct"], marker="o", color="#dc2626", label="Undernourishment (%)")
            l2 = ax_r.plot(india["Year"], india["GDP_per_capita_USD"], marker="s", linestyle="--", color="#2563eb", label="GDP per Capita (USD)")
            axes[1].set_title("India: Undernourishment vs GDP per Capita (Merged)")
            axes[1].set_xlabel("3-Year Period")
            axes[1].set_ylabel("Undernourishment (%)", color="#dc2626")
            ax_r.set_ylabel("GDP per Capita (USD)", color="#2563eb")
            axes[1].tick_params(axis="x", rotation=65, labelsize=7)
            lines = l1 + l2
            axes[1].legend(lines, [l.get_label() for l in lines], loc="center right", fontsize=8)
            axes[1].grid(True, alpha=0.4)

            plt.tight_layout()
            plt.savefig("figures/line3_people_and_india.png", dpi=220)
            plt.close()
        """),
        "fig": "figures/line3_people_and_india.png",
    },
    {
        "part": "Part 6 - Line Charts, Income-Group Trends and Merged Dashboard",
        "title": "4. SDG 2 Zero Hunger Merged Dashboard (GridSpec 2x2)",
        "code": textwrap.dedent("""\
            # 4. Create a 2x2 GridSpec dashboard combining FAO and World Bank insights
            fig = plt.figure(figsize=(13, 9))
            gs = GridSpec(2, 2, figure=fig)

            ax1 = fig.add_subplot(gs[0, 0])
            ax1.hist(latest["Undernourishment_pct"], bins=12, color="steelblue", edgecolor="white")
            ax1.set_title("Undernourishment Across Countries (2023-2025)")
            ax1.set_xlabel("Undernourishment (%)")
            ax1.set_ylabel("Number of Countries")

            ax2 = fig.add_subplot(gs[0, 1])
            top10.sort_values("Undernourishment_pct").plot(
                kind="barh", x="Area", y="Undernourishment_pct", ax=ax2, legend=False, color="#d97706"
            )
            ax2.set_title("Top 10 Countries by Undernourishment (2023-2025)")
            ax2.set_xlabel("Undernourishment (%)")
            ax2.set_ylabel("")

            ax3 = fig.add_subplot(gs[1, 0])
            for col in income_trends.columns:
                ax3.plot(income_trends.index, income_trends[col], marker=".", label=col)
            ax3.set_title("Undernourishment Over Time by Income Level")
            ax3.set_xlabel("3-Year Period")
            ax3.set_ylabel("Mean Undernourishment (%)")
            ax3.tick_params(axis="x", rotation=65, labelsize=7)
            ax3.legend(fontsize=7)
            ax3.grid(True, alpha=0.5)

            ax4 = fig.add_subplot(gs[1, 1])
            ax4.hist(latest["SevereFI_Total_pct"].dropna(), bins=12, color="#b91c1c", edgecolor="white")
            ax4.set_title("Severe Food Insecurity Across Countries (2023-2025)")
            ax4.set_xlabel("Severe Food Insecurity (%)")
            ax4.set_ylabel("Number of Countries")

            fig.suptitle("SDG 2 Zero Hunger Merged Dashboard", fontsize=14, fontweight="bold")
            plt.tight_layout()
            plt.savefig("figures/dashboard_gridspec.png", dpi=220)
            plt.close()
        """),
        "fig": "figures/dashboard_gridspec.png",
    },

    # ---------------- PART 7 ----------------
    {
        "part": "Part 7 - Scatter Plots, Bubble Plot, Merged Correlation and Heatmaps",
        "title": "1. Scatter: Undernourishment vs Severe Food Insecurity (by Income Level)",
        "code": textwrap.dedent("""\
            # 1. Scatter plot: Undernourishment vs Severe Food Insecurity colored by World Bank Income Level
            both = latest.dropna(subset=["Undernourishment_pct", "SevereFI_Total_pct", "Income_Level"]).copy()
            print("Countries plotted:", len(both))
            plt.figure(figsize=(8.5, 5))
            sns.scatterplot(
                data=both, x="Undernourishment_pct", y="SevereFI_Total_pct",
                hue="Income_Level", palette="viridis", s=55, alpha=0.85
            )
            plt.title("Undernourishment vs Severe Food Insecurity by Income Level (2023-2025)")
            plt.xlabel("Undernourishment (%)")
            plt.ylabel("Severe Food Insecurity (%)")
            plt.grid(True, alpha=0.5)
            plt.tight_layout()
            plt.savefig("figures/scatter1_pou_vs_sfi.png", dpi=220)
            plt.close()
        """),
        "fig": "figures/scatter1_pou_vs_sfi.png",
    },
    {
        "part": "Part 7 - Scatter Plots, Bubble Plot, Merged Correlation and Heatmaps",
        "title": "2. Merged Scatters: Undernourishment vs GDP per Capita & Agriculture % GDP",
        "code": textwrap.dedent("""\
            # 2. Dual scatter plots examining economic and agricultural drivers of hunger (2023-2025)
            econ_sub = latest.dropna(subset=["Undernourishment_pct", "GDP_per_capita_USD", "Agriculture_pct_GDP", "Hunger_Tier"]).copy()
            print("Countries with complete FAO + World Bank economic/agri data:", len(econ_sub))

            fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
            sns.scatterplot(
                data=econ_sub, x="GDP_per_capita_USD", y="Undernourishment_pct",
                hue="Hunger_Tier", palette="YlOrRd", s=50, ax=axes[0]
            )
            axes[0].set_xscale("log")
            axes[0].set_title("Undernourishment vs GDP per Capita (Log Scale)")
            axes[0].set_xlabel("GDP per Capita (USD, log scale)")
            axes[0].set_ylabel("Undernourishment (%)")
            axes[0].grid(True, alpha=0.4)

            sns.scatterplot(
                data=econ_sub, x="Agriculture_pct_GDP", y="Undernourishment_pct",
                hue="Hunger_Tier", palette="YlOrRd", s=50, ax=axes[1]
            )
            axes[1].set_title("Undernourishment vs Agriculture (% of GDP)")
            axes[1].set_xlabel("Agriculture, Forestry & Fishing (% of GDP)")
            axes[1].set_ylabel("Undernourishment (%)")
            axes[1].grid(True, alpha=0.4)

            plt.tight_layout()
            plt.savefig("figures/scatter2_econ_agri_drivers.png", dpi=220)
            plt.close()
        """),
        "fig": "figures/scatter2_econ_agri_drivers.png",
    },
    {
        "part": "Part 7 - Scatter Plots, Bubble Plot, Merged Correlation and Heatmaps",
        "title": "3. Scatter (Women vs Men Severe FI) & Bubble Plot (Undernourished Millions)",
        "code": textwrap.dedent("""\
            # 3. Left: Female vs Male Severe FI; Right: Bubble plot sized by Undernourished Millions
            fig, axes = plt.subplots(1, 2, figsize=(13, 5))

            axes[0].scatter(gender["SevereFI_Male_pct"], gender["SevereFI_Female_pct"], alpha=0.75, color="steelblue")
            limit = gender[["SevereFI_Male_pct", "SevereFI_Female_pct"]].max().max()
            axes[0].plot([0, limit], [0, limit], "--", color="gray", label="Equal for men and women")
            axes[0].set_title("Severe Food Insecurity: Women vs Men (2023-2025)")
            axes[0].set_xlabel("Men (%)")
            axes[0].set_ylabel("Women (%)")
            axes[0].legend()
            axes[0].grid(True, alpha=0.4)

            bubble = latest.dropna(subset=["Undernourishment_pct", "SevereFI_Total_pct", "Undernourished_million"]).copy()
            bubble_size = bubble["Undernourished_million"] / bubble["Undernourished_million"].max() * 1400 + 15
            axes[1].scatter(bubble["Undernourishment_pct"], bubble["SevereFI_Total_pct"], s=bubble_size, alpha=0.45, color="#2563eb", edgecolor="#1e3a8a")
            for _, row in bubble.nlargest(4, "Undernourished_million").iterrows():
                short_name = "DR Congo" if "Democratic Republic of the Congo" in row["Area"] else row["Area"]
                offset = (-8, 6) if short_name == "DR Congo" else (6, 5)
                align = "right" if short_name == "DR Congo" else "left"
                axes[1].annotate(short_name, (row["Undernourishment_pct"], row["SevereFI_Total_pct"]),
                                 fontsize=8, fontweight="bold", xytext=offset, textcoords="offset points", ha=align)
            axes[1].set_title("Bubble Plot: PoU vs Severe FI (Size = Undernourished Millions)")
            axes[1].set_xlabel("Undernourishment (%)")
            axes[1].set_ylabel("Severe Food Insecurity (%)")
            axes[1].grid(True, alpha=0.4)

            plt.tight_layout()
            plt.savefig("figures/scatter3_gender_and_bubble.png", dpi=220)
            plt.close()
        """),
        "fig": "figures/scatter3_gender_and_bubble.png",
    },
    {
        "part": "Part 7 - Scatter Plots, Bubble Plot, Merged Correlation and Heatmaps",
        "title": "4. Merged Correlation Matrix & Heatmap (FAO + World Bank Indicators)",
        "code": textwrap.dedent("""\
            # 4. Compute and plot correlation matrix across both FAO and World Bank indicators
            corr_cols = [
                "Undernourishment_pct", "Undernourished_million", "SevereFI_Total_pct",
                "SevereFI_Male_pct", "SevereFI_Female_pct",
                "Log_GDP_per_capita", "Agriculture_pct_GDP", "Rural_pop_pct", "Food_production_index"
            ]
            correlation_matrix = merged_clean[corr_cols].corr()
            print("----- MERGED CORRELATION MATRIX (ALL COUNTRY-PERIODS) -----")
            print(correlation_matrix.round(3))

            plt.figure(figsize=(10, 6.8))
            sns.heatmap(correlation_matrix, annot=True, cmap="coolwarm", fmt=".2f", center=0)
            plt.title("Merged Correlation Heatmap: FAO Food Security + World Bank Context")
            plt.xticks(rotation=35, ha="right", fontsize=8.5)
            plt.yticks(fontsize=8.5)
            plt.tight_layout()
            plt.savefig("figures/heatmap1_merged_corr.png", dpi=220)
            plt.close()
        """),
        "fig": "figures/heatmap1_merged_corr.png",
    },
    {
        "part": "Part 7 - Scatter Plots, Bubble Plot, Merged Correlation and Heatmaps",
        "title": "5. Temporal Heatmap: 15 Highest-Prevalence Countries Over Time",
        "code": textwrap.dedent("""\
            # 5. Heatmap of undernourishment across 6 milestone periods for the 15 hardest-hit countries
            heat_periods = ["2000-2002", "2004-2006", "2008-2010", "2012-2014", "2016-2018", "2023-2025"]
            top15_countries = latest.nlargest(15, "Undernourishment_pct")["Area"]
            heat_data = pou_wide.loc[top15_countries, heat_periods]

            plt.figure(figsize=(10, 6.5))
            sns.heatmap(heat_data, annot=True, fmt=".1f", cmap="YlOrRd")
            plt.title("Undernourishment (%) - 15 Highest-Prevalence Countries (2000-2002 to 2023-2025)")
            plt.xlabel("3-Year Period")
            plt.ylabel("Country")
            plt.tight_layout()
            plt.savefig("figures/heatmap2_top15_temporal.png", dpi=220)
            plt.close()
        """),
        "fig": "figures/heatmap2_top15_temporal.png",
    },

    # ---------------- PART 8 ----------------
    {
        "part": "Part 8 - Boxplots, Violin Plots, Pairplot, KDE and Barplots",
        "title": "1. Boxplot & Violin Plot: Undernourishment by Period and by Income Level",
        "code": textwrap.dedent("""\
            # 1. Boxplot across 3 benchmark periods and Boxplot across World Bank Income Levels (2023-2025)
            compare_periods = ["2000-2002", "2010-2012", "2023-2025"]
            period_data = merged_clean[merged_clean["Year"].isin(compare_periods)]

            fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
            sns.boxplot(data=period_data, x="Year", y="Undernourishment_pct",
                        order=compare_periods, color="lightblue", ax=axes[0])
            axes[0].set_title("Undernourishment (%) by Benchmark Period")
            axes[0].set_xlabel("3-Year Period")
            axes[0].set_ylabel("Undernourishment (%)")

            sns.boxplot(data=latest.dropna(subset=["Income_Level"]), x="Income_Level", y="Undernourishment_pct",
                        palette="Set2", hue="Income_Level", legend=False, ax=axes[1])
            axes[1].set_title("Undernourishment (%) by World Bank Income Level (2023-2025)")
            axes[1].set_xlabel("Income Level")
            axes[1].set_ylabel("Undernourishment (%)")
            axes[1].tick_params(axis="x", rotation=15)

            plt.tight_layout()
            plt.savefig("figures/boxplots_period_and_income.png", dpi=220)
            plt.close()
        """),
        "fig": "figures/boxplots_period_and_income.png",
    },
    {
        "part": "Part 8 - Boxplots, Violin Plots, Pairplot, KDE and Barplots",
        "title": "2. Violin Plots & KDE Plots (Periods and Gender)",
        "code": textwrap.dedent("""\
            # 2. Violin plot by period & KDE plots comparing 2000-2002 vs 2023-2025 and Women vs Men
            gender_long = gender[["Area", "SevereFI_Male_pct", "SevereFI_Female_pct"]].melt(
                id_vars="Area", var_name="Group", value_name="Severe_FI_pct"
            )
            gender_long["Group"] = gender_long["Group"].map(
                {"SevereFI_Male_pct": "Men", "SevereFI_Female_pct": "Women"}
            )

            fig, axes = plt.subplots(1, 3, figsize=(14, 4.4))
            sns.violinplot(data=period_data, x="Year", y="Undernourishment_pct",
                           order=compare_periods, color="lightblue", cut=0, ax=axes[0])
            axes[0].set_title("Violin: PoU by Period")
            axes[0].set_xlabel("3-Year Period")
            axes[0].set_ylabel("Undernourishment (%)")

            sns.kdeplot(
                data=merged_clean[merged_clean["Year"].isin(["2000-2002", "2023-2025"])],
                x="Undernourishment_pct", hue="Year", common_norm=False, cut=0, ax=axes[1]
            )
            axes[1].set_title("KDE: PoU 2000-2002 vs 2023-2025")
            axes[1].set_xlabel("Undernourishment (%)")

            sns.kdeplot(data=gender_long, x="Severe_FI_pct", hue="Group", common_norm=False, cut=0, ax=axes[2])
            axes[2].set_title("KDE: Severe FI by Gender (2023-2025)")
            axes[2].set_xlabel("Severe Food Insecurity (%)")

            plt.tight_layout()
            plt.savefig("figures/violin_and_kdes.png", dpi=220)
            plt.close()
        """),
        "fig": "figures/violin_and_kdes.png",
    },
    {
        "part": "Part 8 - Boxplots, Violin Plots, Pairplot, KDE and Barplots",
        "title": "3. Pairplot of Merged Food Security & Economic Indicators (2023-2025)",
        "code": textwrap.dedent("""\
            # 3. Pairplot combining FAO food security and World Bank economic/agrarian metrics
            pair_cols = ["Undernourishment_pct", "SevereFI_Total_pct", "Log_GDP_per_capita", "Agriculture_pct_GDP"]
            pair_data = latest.dropna(subset=pair_cols + ["Hunger_Tier"])[pair_cols + ["Hunger_Tier"]].copy()
            pair_data["Hunger_Tier"] = pair_data["Hunger_Tier"].astype(str)
            tier_order = [t for t in tier_labels if t in pair_data["Hunger_Tier"].unique()]
            print("Number of countries used for Pairplot:", len(pair_data))

            g = sns.pairplot(pair_data, hue="Hunger_Tier", hue_order=tier_order, diag_kind="hist", height=2.2)
            g.figure.suptitle("Pairplot of Merged SDG 2 & World Bank Indicators (2023-2025)", y=1.02, fontsize=12)
            g.savefig("figures/pairplot_merged.png", dpi=200, bbox_inches="tight")
            plt.close()
        """),
        "fig": "figures/pairplot_merged.png",
    },
    {
        "part": "Part 8 - Boxplots, Violin Plots, Pairplot, KDE and Barplots",
        "title": "4. Barplots: Biggest Long-Term Changes & World Bank Regional Averages",
        "code": textwrap.dedent("""\
            # 4. Left: Biggest improvements & increases (2000-2002 to 2023-2025); Right: Mean PoU by WB Region
            extremes = pd.concat([change.head(8), change.tail(8)]).reset_index()
            extremes.columns = ["Country", "Change"]
            extremes["Direction"] = np.where(extremes["Change"] < 0, "Improved", "Worsened")

            reg_summary = (
                latest.dropna(subset=["Region"])
                .groupby("Region")["Undernourishment_pct"]
                .mean()
                .sort_values(ascending=True)
                .reset_index()
            )

            fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.8))
            sns.barplot(data=extremes, x="Change", y="Country", hue="Direction", dodge=False, ax=axes[0])
            axes[0].set_title("Change in Undernourishment (2000-2002 to 2023-2025)")
            axes[0].set_xlabel("Change (percentage points)")
            axes[0].set_ylabel("")

            sns.barplot(data=reg_summary, x="Undernourishment_pct", y="Region", color="steelblue", ax=axes[1])
            axes[1].set_title("Mean Undernourishment by WB Region (2023-2025)")
            axes[1].set_xlabel("Mean Undernourishment (%)")
            axes[1].set_ylabel("")

            plt.tight_layout()
            plt.savefig("figures/barplots_changes_and_regions.png", dpi=220, bbox_inches="tight")
            plt.close()
        """),
        "fig": "figures/barplots_changes_and_regions.png",
    },
]

def run_all():
    os.chdir(BASE_DIR)
    env = {}
    results = []
    for idx, cell in enumerate(CELLS, 1):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            exec(cell["code"], env)
        out = buf.getvalue().rstrip()
        results.append({
            "index": idx,
            "part": cell["part"],
            "title": cell["title"],
            "code": cell["code"].strip(),
            "output": out,
            "fig": cell.get("fig"),
        })
        print(f"[CELL {idx:02d}] {cell['part']} :: {cell['title']} -> stdout {len(out)} chars, fig={cell.get('fig')}")
        if cell.get("fig") and not os.path.exists(cell["fig"]):
            raise FileNotFoundError(f"Expected figure missing: {cell['fig']}")

    # Save structured execution results for PDF & notebook builder
    with open(os.path.join(BASE_DIR, "scripts", "executed_cells.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    # Also build & save a clean .ipynb notebook with outputs
    nb_cells = [
        {
            "cell_type": "markdown",
            "metadata": {},
            "source": [
                "# SDG 2 (Zero Hunger) — Merged Multi-Dataset & GeoJSON Geospatial Analysis\n",
                "\n",
                "- **Dataset 1**: FAO Suite of Food Security Indicators (`data/UN_food_security.csv`)\n",
                "- **Dataset 2**: World Bank Socioeconomic & Agricultural Context (`data/world_bank_sdg2_context.csv`)\n",
                "- **Geospatial Layer**: Natural Earth World Countries GeoJSON (`data/world_countries.geojson`)\n",
            ],
        }
    ]
    last_part = None
    for r in results:
        if r["part"] != last_part:
            nb_cells.append({
                "cell_type": "markdown",
                "metadata": {},
                "source": [f"## {r['part']}\n"],
            })
            last_part = r["part"]
        nb_cells.append({
            "cell_type": "markdown",
            "metadata": {},
            "source": [f"### {r['title']}\n"],
        })
        outputs = []
        if r["output"]:
            outputs.append({
                "name": "stdout",
                "output_type": "stream",
                "text": [line + "\n" for line in r["output"].splitlines()],
            })
        if r["fig"]:
            with open(r["fig"], "rb") as imgf:
                b64 = base64.b64encode(imgf.read()).decode("ascii")
            outputs.append({
                "data": {"image/png": b64, "text/plain": ["<Figure>"]},
                "metadata": {},
                "output_type": "display_data",
            })
        nb_cells.append({
            "cell_type": "code",
            "execution_count": r["index"],
            "metadata": {},
            "outputs": outputs,
            "source": [line + "\n" for line in r["code"].splitlines()],
        })

    nb = {
        "cells": nb_cells,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python", "version": "3.14"},
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }
    nb_path = os.path.join(BASE_DIR, "SDG2_Zero_Hunger_Merged_GeoJSON.ipynb")
    with open(nb_path, "w", encoding="utf-8") as f:
        json.dump(nb, f, indent=1, ensure_ascii=False)
    print("Saved executed notebook:", nb_path)

if __name__ == "__main__":
    run_all()
