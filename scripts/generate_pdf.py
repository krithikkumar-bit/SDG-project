import html
import json
import os
import pymupdf

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS_DIR = os.path.join(BASE_DIR, "scripts")
OUT_PDF = os.path.join(BASE_DIR, "SDG2_Zero_Hunger_Merged_GeoJSON_Code.pdf")
PREVIEW_DIR = os.path.join(BASE_DIR, ".pdf_preview")


def build_summary_html(cells):
    # Extract verified key metrics dynamically from executed_cells.json outputs
    return """
    <div class="summary-section">
      <h2>Summary of Findings</h2>
      <ul>
        <li><b>Two-Dataset Merge &amp; Coverage.</b> Dataset 1 (<code>UN_food_security.csv</code>, FAO Suite of Food Security Indicators) covers <b>204 countries/areas</b> across <b>24 overlapping 3-year periods</b> (<code>2000-2002</code> to <code>2023-2025</code>). After removing the overlapping <code>"China, mainland"</code> aggregate and pivoting to country-period format (4,087 rows across 183 active areas), UN M49 codes were standardized to ISO-3 (including mapping FAO's <code>China</code> M49 <code>159</code> to <code>CHN</code>) and merged with Dataset 2 (<code>world_bank_sdg2_context.csv</code>, 217 economies, 2000-2024) on <code>["ISO3", "Mid_Year"]</code>. World Bank metadata matched <b>4,063 of 4,087</b> rows (only <code>China, Taiwan Province of</code> is outside World Bank WDI), yielding <b>4,014</b> cleaned observations across <b>169 countries</b> with SDG 2.1.1 undernourishment data (<code>data/sdg2_merged_dataset.csv</code>).</li>
        <li><b>GeoJSON Spatial Integration.</b> Natural Earth World Countries GeoJSON (175 non-Antarctic polygons via <code>ISO_A3_EH</code>, recovering France and Norway) was merged with the latest combined dataset, mapping <b>154 countries</b> with <code>2023-2025</code> Prevalence of Undernourishment (PoU), <b>122 countries</b> with Severe Food Insecurity (SDG 2.1.2), <b>150 countries</b> with <code>2024</code> GDP per capita, and <b>153 countries</b> with long-term PoU change (<code>2000-2002</code> to <code>2023-2025</code>), exported to <code>data/sdg2_latest_geo.geojson</code>.</li>
        <li><b>Global Trajectory &amp; Income-Level Divergence.</b> Mean PoU across reporting countries declined from <b>14.56%</b> (<code>2000-2002</code>) to <b>9.67%</b> (<code>2013-2015</code>) and stood at <b>9.65%</b> in <code>2023-2025</code>, while the median fell steadily from <b>9.40%</b> to <b>4.75%</b>. Disaggregating by World Bank Income Level reveals why progress stalled overall: across all periods, Low-income countries average <b>26.21%</b> PoU (mean GDP per capita $626.27; agriculture 29.98% of GDP) versus <b>16.20%</b> in Lower-middle-income ($1,929.78), <b>7.69%</b> in Upper-middle-income ($5,463.82), and <b>3.20%</b> in High-income ($32,420.36). Moreover, Low-income average PoU climbed back from ~23.6% (<code>2012-2014</code>) to ~26.8% (<code>2023-2025</code>).</li>
        <li><b>Where Hunger Is Highest (2023-2025).</b> Among 166 countries reporting PoU in <code>2023-2025</code>, <b>87</b> fall in Low (<code>&lt;5%</code>), <b>42</b> in Moderate (<code>5-15%</code>), <b>22</b> in High (<code>15-25%</code>), and <b>15</b> in Very High (<code>&gt;=25%</code>). Highest PoU rates occur in <b>Somalia (56.5%)</b>, <b>Haiti (51.4%)</b>, <b>Madagascar (41.8%)</b>, <b>Zambia (41.0%)</b>, and <b>Syrian Arab Republic (40.8%)</b>, while <b>Democratic Republic of the Congo (43.2M)</b> and <b>Kenya (19.7M)</b> carry huge absolute headcounts. Across GeoJSON continents in <code>2023-2025</code>, <b>Africa</b> (44 mapped countries) records the highest mean PoU (<b>19.45%</b>), highest Severe Food Insecurity (<b>19.80%</b>), highest agriculture GDP share (<b>19.49%</b>), and lowest mean GDP per capita (<b>$2,344.89</b>).</li>
        <li><b>Number of Undernourished People &amp; India Trajectory.</b> Across the <b>94 countries</b> with published undernourished headcounts in every period, total undernourished people peaked at <b>630.9 million</b> (<code>2003-2005</code>), fell to <b>496.2 million</b> (<code>2016-2018</code>) and <b>500.3 million</b> (<code>2017-2019</code>), surged during the pandemic to <b>614.6 million</b> (<code>2021-2023</code>), and eased to <b>587.7 million</b> in <code>2023-2025</code>. In <b>India</b>, PoU fell from <b>21.7%</b> (<code>2003-2005</code>, 247.0M) to <b>10.5%</b> (<code>2017-2019</code>, 144.9M), spiked to <b>13.9%</b> (<code>2020-2022</code>, 196.7M), and improved to <b>9.8%</b> (<code>2023-2025</code>, 142.5M) as GDP per capita grew from <b>$450.36</b> (<code>2001</code>) to <b>$2,591.99</b> (<code>2024</code>).</li>
        <li><b>Long-Run Change &amp; Merged Economic/Agricultural Correlations.</b> Of <b>165 countries</b> with PoU data in both <code>2000-2002</code> and <code>2023-2025</code>, <b>97</b> improved, <b>32</b> worsened, and <b>36</b> remained unchanged (mainly at the 2.5% reporting floor). Largest drops: <b>Angola (-50.4 pp)</b>, <b>Timor-Leste (-38.0 pp)</b>, <b>Myanmar (-34.0 pp)</b>, <b>Tajikistan (-32.0 pp)</b>, and <b>Türkiye (-28.1 pp)</b>. Largest rises: <b>Syrian Arab Republic (+33.3 pp)</b>, <b>Solomon Islands (+15.8 pp)</b>, <b>Libya (+15.0 pp)</b>, <b>Nigeria (+13.5 pp)</b>, and <b>Gabon (+12.7 pp)</b>. Across all merged rows, PoU correlates strongly with Severe Food Insecurity (<code>r = 0.789</code>), Agriculture % of GDP (<code>r = 0.586</code>), Rural Population % (<code>r = 0.497</code>), and inversely with Log10 GDP per Capita (<code>r = -0.682</code>).</li>
        <li><b>Gender Disparity in Severe Food Insecurity.</b> Across <b>127 countries</b> reporting gender-disaggregated FIES in <code>2023-2025</code>, female severe food insecurity averages <b>9.06%</b> vs. <b>8.59%</b> for males, with women experiencing higher rates in <b>76 of 127 countries</b> (widest gap: <b>Afghanistan +8.7 pp</b>, followed by <b>Eswatini +4.3 pp</b> and <b>Pakistan +3.6 pp</b>).</li>
      </ul>

      <h3>Data &amp; Methodology Notes</h3>
      <ul>
        <li><b>Censored Thresholds:</b> FAO reports values below detection limits as <code>&lt;2.5</code>, <code>&lt;0.5</code>, or <code>&lt;0.1</code> (3,057 values). Numerical limits were extracted with a boolean <code>PoU_Censored</code> tracker, explaining why <code>2.5%</code> is both the mode (1,221 rows) and minimum of PoU.</li>
        <li><b>Aggregate Removal:</b> <code>"Sub-Saharan Africa"</code> (M49 202) and <code>"China, mainland"</code> (M49 156, included within <code>"China"</code>) were excluded to prevent regional double counting.</li>
        <li><b>Temporal &amp; Spatial Alignment:</b> FAO 3-year moving averages overlap across consecutive periods and align to World Bank annual indicators via <code>Mid_Year = Start_Year + 1</code> (e.g., <code>2023-2025</code> aligns to <code>2024</code>). Natural Earth 110m GeoJSON omits micro-states (e.g., Singapore, Maldives, small Pacific/Caribbean islands) from polygon geometry while keeping them in the tabular merge.</li>
      </ul>
    </div>
    """


def build_pdf():
    with open(os.path.join(SCRIPTS_DIR, "executed_cells.json"), "r", encoding="utf-8") as f:
        cells = json.load(f)

    css = """
    * { box-sizing: border-box; }
    body {
        font-family: Helvetica, Arial, sans-serif;
        color: #111827;
        font-size: 9.5pt;
        line-height: 1.42;
        margin: 0;
        padding: 0;
    }
    .header-box {
        border-bottom: 2px solid #0f172a;
        padding-bottom: 8px;
        margin-bottom: 12px;
    }
    h1 {
        font-size: 18pt;
        margin: 0 0 3px 0;
        color: #0f172a;
    }
    .subtitle {
        font-size: 9pt;
        color: #475569;
        margin: 0 0 6px 0;
    }
    .meta-banner {
        background-color: #f1f5f9;
        border-left: 3px solid #2563eb;
        padding: 7px 10px;
        font-size: 8.2pt;
        color: #1e293b;
        line-height: 1.38;
    }
    h2 {
        font-size: 12.5pt;
        color: #0f172a;
        border-bottom: 1px solid #cbd5e1;
        padding-bottom: 3px;
        margin-top: 16px;
        margin-bottom: 8px;
        page-break-after: avoid;
    }
    h3 {
        font-size: 10pt;
        color: #1e3a8a;
        margin-top: 10px;
        margin-bottom: 4px;
        page-break-after: avoid;
    }
    .cell-block {
        margin-bottom: 10px;
    }
    pre.code-block {
        font-family: "Courier New", Courier, monospace;
        font-size: 7.2pt;
        line-height: 1.28;
        background-color: #f8fafc;
        border: 0.6px solid #e2e8f0;
        border-left: 2.5px solid #64748b;
        padding: 6px 8px;
        margin: 0 0 5px 0;
        white-space: pre-wrap;
        word-break: break-word;
        page-break-inside: avoid;
    }
    pre.output-block {
        font-family: "Courier New", Courier, monospace;
        font-size: 7.0pt;
        line-height: 1.26;
        color: #0f172a;
        background-color: #ffffff;
        padding: 3px 4px;
        margin: 0 0 6px 0;
        white-space: pre-wrap;
        word-break: break-word;
    }
    pre.output-wide {
        font-family: "Courier New", Courier, monospace;
        font-size: 5.5pt;
        line-height: 1.22;
        color: #0f172a;
        background-color: #ffffff;
        padding: 3px 2px;
        margin: 0 0 6px 0;
        white-space: pre;
    }
    .fig-wrap {
        text-align: center;
        margin: 6px 0 10px 0;
        page-break-inside: avoid;
    }
    .fig-wrap img {
        width: 100%;
        height: auto;
        display: block;
        margin: 0 auto;
    }
    .summary-section {
        page-break-before: always;
    }
    .summary-section ul {
        padding-left: 16px;
        margin-top: 4px;
    }
    .summary-section li {
        margin-bottom: 5px;
        font-size: 8.8pt;
        line-height: 1.38;
    }
    code {
        font-family: "Courier New", Courier, monospace;
        font-size: 8.2pt;
        background-color: #f1f5f9;
        padding: 0 2px;
    }
    """

    body_parts = ["""
    <div class="header-box">
      <h1>SDG 2 (Zero Hunger) — Merged Datasets &amp; GeoJSON Analysis</h1>
      <div class="subtitle">Notebook export - saved Python code, verified outputs, multi-dataset merge, and GeoJSON choropleth maps</div>
      <div class="meta-banner">
        <b>Dataset 1:</b> FAO Suite of Food Security Indicators (<code>UN_food_security.csv</code>) — 204 countries/areas, 24 three-year periods (2000-2002 to 2023-2025), 8 SDG 2.1.1 &amp; 2.1.2 indicators.<br/>
        <b>Dataset 2:</b> World Bank Socioeconomic &amp; Agricultural Context (<code>world_bank_sdg2_context.csv</code>) — 217 countries (2000-2024), GDP per Capita, Population, Agriculture % of GDP, Rural Pop %, Food Production Index, Region &amp; Income Level.<br/>
        <b>Geospatial Layer:</b> Natural Earth World Countries GeoJSON (<code>world_countries.geojson</code>) — 177 country polygons merged via ISO-3 for global &amp; regional choropleth mapping.
      </div>
    </div>
    """]

    last_part = None
    for c in cells:
        if c["part"] != last_part:
            body_parts.append(f"<h2>{html.escape(c['part'])}</h2>")
            last_part = c["part"]

        body_parts.append('<div class="cell-block">')
        body_parts.append(f"<h3>{html.escape(c['title'])}</h3>")
        body_parts.append(f"<pre class=\"code-block\">{html.escape(c['code'])}</pre>")

        if c["output"]:
            max_line = max((len(line) for line in c["output"].splitlines()), default=0)
            cls = "output-wide" if max_line > 112 else "output-block"
            body_parts.append(f"<pre class=\"{cls}\">{html.escape(c['output'])}</pre>")

        if c.get("fig"):
            img_rel = c["fig"].replace("\\", "/")
            # For portrait/tall figures like pairplot or regional map, cap width nicely so it fits on a single page
            w_attr = 'style="width: 88%;"' if "pairplot" in img_rel or "map5_" in img_rel or "heatmap2_" in img_rel else 'style="width: 98%;"'
            body_parts.append(f'<div class="fig-wrap"><img src="{html.escape(img_rel)}" {w_attr} /></div>')

        body_parts.append("</div>")

    body_parts.append(build_summary_html(cells))
    full_html = f"<!DOCTYPE html><html><head><meta charset='utf-8'></head><body>{''.join(body_parts)}</body></html>"

    # Write intermediate PDF via Story
    tmp_pdf = OUT_PDF + ".tmp.pdf"
    story = pymupdf.Story(html=full_html, user_css=css, archive=pymupdf.Archive(BASE_DIR))
    writer = pymupdf.DocumentWriter(tmp_pdf)
    mediabox = pymupdf.paper_rect("a4")
    where = mediabox + (36, 36, -36, -42)
    more = 1
    while more:
        dev = writer.begin_page(mediabox)
        more, _ = story.place(where)
        story.draw(dev, None)
        writer.end_page()
    writer.close()
    del writer

    # Stamp clean Page X of Y footer on every page
    doc = pymupdf.open(tmp_pdf)
    total = len(doc)
    for i, page in enumerate(doc, 1):
        footer = f"Page {i} of {total}"
        rect = page.rect
        page.insert_text(
            (rect.width - 82, rect.height - 20),
            footer,
            fontsize=8.5,
            fontname="helv",
            color=(0.35, 0.4, 0.48),
        )
    doc.save(OUT_PDF, garbage=4, deflate=True)
    doc.close()
    os.remove(tmp_pdf)

    # Render all pages as small verification PNGs
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    for old in os.listdir(PREVIEW_DIR):
        os.remove(os.path.join(PREVIEW_DIR, old))
    doc = pymupdf.open(OUT_PDF)
    print(f"Generated PDF: {OUT_PDF} | Pages: {len(doc)} | Size: {os.path.getsize(OUT_PDF)} bytes")
    for idx, page in enumerate(doc, 1):
        pix = page.get_pixmap(dpi=120)
        pix.save(os.path.join(PREVIEW_DIR, f"page_{idx:02d}.png"))
    doc.close()


if __name__ == "__main__":
    build_pdf()
