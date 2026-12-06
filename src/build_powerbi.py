"""
Step 5: build a ready-to-open Power BI project (PBIP) from the analysis data.

Creates:
  powerbi/data/*.csv                  - tidy tables for Power BI
  powerbi/BeautyAI.pbip               - double-click this in Power BI Desktop
  powerbi/BeautyAI.SemanticModel/     - data model: tables, links, formulas (TMDL)
  powerbi/BeautyAI.Report/            - 5 designed report pages (PBIR) + dark theme

Run from the project folder:  python src/build_powerbi.py
"""
import csv
import json
import shutil
import uuid
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
PBI = ROOT / "powerbi"
PBI_DATA = PBI / "data"
DEFAULT_FOLDER = r"D:\New folder (2)\BeautyAI_powerbi\BeautyAI\powerbi\data"   # change in Power BI: Transform data > Edit parameters > DataFolder
NAME = "BeautyAI"
APPS = ["ChatGPT", "Claude", "Gemini", "Perplexity"]
WEB_APPS = {"ChatGPT", "Perplexity"}
RETAILERS = {"nykaa.com", "purplle.com", "tirabeauty.com", "amazon.in", "flipkart.com", "1mg.com", "smytten.com",
             "myntra.com", "blinkit.com", "instamart.in", "swiggy.com", "bigbasket.com", "zeptonow.com"}

SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition"
VC_SCHEMA = f"{SCHEMA}/visualContainer/2.0.0/schema.json"

# ------------------------------------------------------------------ colours
BG, PANEL, LINE = "#0F0A14", "#1B1324", "#2E2140"
TEXT, MUTED = "#F4EAF2", "#B9A8BC"
ROSE, LAVENDER, GOLD, TEAL, CORAL, SKY, MAUVE, SLATE = (
    "#FF4F8B", "#9B7BFF", "#F7B955", "#2DD4BF", "#FF8A65", "#60A5FA", "#C084FC", "#94A3B8")
ORIGIN_COLOURS = {"Indian": ROSE, "Global": LAVENDER, "Korean": GOLD, "Unknown": SLATE, "Generic": TEAL}
SITE_COLOURS = {"Retailer": GOLD, "Blog & media": LAVENDER, "Brand website": ROSE}


def tag():
    return str(uuid.uuid4())


def read(path):
    with open(path, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def write_csv(name, fields, rows):
    with open(PBI_DATA / name, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(fields)
        w.writerows(rows)


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")


def write_text(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


# ================================================================== 1. data tables
def build_data():
    PBI_DATA.mkdir(parents=True, exist_ok=True)
    questions = read(DATA / "questions.csv")
    answers = read(DATA / "answers.csv")
    mentions = read(DATA / "mentions.csv")
    brands = read(DATA / "brands.csv")
    board = {r["brand"]: r["overall_rank"] for r in read(DATA / "analysis" / "leaderboard.csv")}
    pairs = read(DATA / "analysis" / "app_agreement.csv")

    pretty = lambda c: c.replace("_", " ").capitalize()
    write_csv("questions.csv", ["question_id", "category", "skin_type", "budget", "language", "question"],
              [[q["question_id"], pretty(q["category"]), q["skin_type"], q["budget"],
                "Hinglish" if q["language"] == "hinglish" else "English", q["question"]] for q in questions])
    write_csv("apps.csv", ["app", "search_mode"], [[a, "Web search" if a in WEB_APPS else "Memory"] for a in APPS])

    used = {m["brand"] for m in mentions}
    write_csv("brands.csv", ["brand", "origin", "overall_rank"],
              [[b["brand"], b["origin"], int(board.get(b["brand"], 999))] for b in brands if b["brand"] in used])

    clean = lambda t: " ".join(t.split())
    write_csv("answers.csv", ["answer_id", "question_id", "app", "used_web", "n_products", "n_links", "recommended_products", "answer_text"],
              [[f"{a['app']}|{a['question_id']}", a["question_id"], a["app"], a["used_web"], int(a["n_products"]), int(a["n_links"]),
                clean(a["recommended_products"]).replace(" | ", "  •  "), clean(a["answer_text"])] for a in answers])

    best = defaultdict(lambda: 99)   # each brand once per answer, with its best position
    for m in mentions:
        key = (f"{m['app']}|{m['question_id']}", m["brand"])
        best[key] = min(best[key], int(m["rank"]))
    write_csv("brand_mentions.csv", ["answer_id", "brand", "best_rank"], [[k[0], k[1], r] for k, r in best.items()])

    site_owner = {r["domain"]: r["brand_owned"] for r in read(DATA / "analysis" / "cited_websites.csv")}
    rows = []
    for a in answers:
        for link in [x.strip() for x in a["cited_links"].split("|") if x.strip()]:
            d = urlparse(link if "://" in link else "https://" + link).netloc.lower().removeprefix("www.")
            if not d:
                continue
            if d in RETAILERS or any(d.endswith("." + r) for r in RETAILERS):
                site_type, owner = "Retailer", ""
            elif site_owner.get(d):
                site_type, owner = "Brand website", site_owner[d]
            else:
                site_type, owner = "Blog & media", ""
            rows.append([f"{a['app']}|{a['question_id']}", d, site_type, owner, link])
    write_csv("citations.csv", ["answer_id", "domain", "site_type", "site_brand", "url"], rows)

    write_csv("app_pairs.csv", ["App pair", "Brand overlap", "Same #1 brand"],
              [[f"{p['app_1']} vs {p['app_2']}", float(p["avg_overlap_%"]) / 100, float(p["same_first_brand_%"]) / 100] for p in pairs])


def insights():
    """Headline numbers for the insight panels, computed from the analysis files so they stay accurate."""
    board = read(DATA / "analysis" / "leaderboard.csv")
    pairs = sorted(read(DATA / "analysis" / "app_agreement.csv"), key=lambda r: -float(r["avg_overlap_%"]))
    gaps = read(DATA / "analysis" / "web_vs_memory.csv")
    origin = {r["app"]: r for r in read(DATA / "analysis" / "origin_share.csv") if r["language"] == "all"}
    sites = read(PBI_DATA / "citations.csv")
    lead, second = board[0], board[1]
    ratio = float(lead["avg_mention_%"]) / float(second["avg_mention_%"])
    mentions = read(PBI_DATA / "brand_mentions.csv")
    brand_origin = {b["brand"]: b["origin"] for b in read(PBI_DATA / "brands.csv")}
    share = lambda o: 100 * sum(brand_origin[m["brand"]] == o for m in mentions) / len(mentions)
    dec = max(APPS, key=lambda a: float(next(r for r in board if r["brand"] == gaps[0]["brand"])[f"{a}_mention_%"]))
    gb = next(r for r in board if r["brand"] == gaps[0]["brand"])
    low_app = min(APPS, key=lambda a: float(gb[f"{a}_mention_%"]))
    most_indian = max(origin.values(), key=lambda r: float(r["Indian_%"]))
    least_indian = min(origin.values(), key=lambda r: float(r["Indian_%"]))
    site_n = defaultdict(int)
    for s in sites:
        site_n[s["site_type"]] += 1
    pct = lambda k: 100 * site_n[k] / len(sites)
    return {
        "lead": (f"{lead['brand']} leads by a mile", f"Mentioned in {float(lead['avg_mention_%']):.1f}% of AI answers, "
                 f"{ratio:.1f}x the next brand ({second['brand']}, {float(second['avg_mention_%']):.1f}%)."
                 + (" It is #1 on all 4 apps." if all(max(board, key=lambda r: float(r[f"{a}_mention_%"]))["brand"] == lead["brand"] for a in APPS) else "")),
        "indian": ("Indian brands own the shelf", f"{share('Indian'):.0f}% of brand mentions go to Indian brands, "
                   f"{share('Global'):.0f}% to global ones and only {share('Korean'):.0f}% to K-beauty."),
        "agree": ("The apps rarely agree", f"For the same question, two apps share only {float(pairs[-1]['avg_overlap_%']):.0f}-"
                  f"{float(pairs[0]['avg_overlap_%']):.0f}% of their brands. Your shortlist depends on which app you ask."),
        "web": ("Web search changes the answer", f"{gaps[0]['brand']} appears in {float(gb[f'{dec}_mention_%']):.0f}% of "
                f"{dec}'s answers but {float(gb[f'{low_app}_mention_%']):.0f}% of {low_app}'s."),
        "pairs": ("Who agrees with whom", f"{pairs[0]['app_1']} and {pairs[0]['app_2']} agree most ({float(pairs[0]['avg_overlap_%']):.0f}% "
                  f"overlap, same #1 pick in {float(pairs[0]['same_first_brand_%']):.0f}% of questions). "
                  f"{pairs[-1]['app_1']} and {pairs[-1]['app_2']} agree least ({float(pairs[-1]['avg_overlap_%']):.0f}%)."),
        "origin_app": ("Home-grown bias varies", f"{most_indian['app']} is the most 'Indian' ({float(most_indian['Indian_%']):.0f}% of mentions); "
                       f"{least_indian['app']} the least ({float(least_indian['Indian_%']):.0f}%)."),
        "gap": ("Searching favours newer D2C brands", "Web-search apps lean towards " + ", ".join(
                    f"{g['brand']} (+{float(g['gap_points']):.1f} pts)" for g in gaps[:3]) +
                "; memory apps stick to " + " and ".join(g["brand"] for g in gaps[::-1][:2]) + "."),
        "sites": ("Where the answers come from", f"{pct('Retailer'):.0f}% of citations point to shopping sites, "
                  f"{pct('Blog & media'):.0f}% to blogs and listicles, and {pct('Brand website'):.0f}% to brands' own websites."),
    }


# ================================================================== 2. semantic model (TMDL)
TABLES = {
    "questions": [("question_id", "string"), ("category", "string"), ("skin_type", "string"),
                  ("budget", "string"), ("language", "string"), ("question", "string")],
    "apps": [("app", "string"), ("search_mode", "string")],
    "brands": [("brand", "string"), ("origin", "string"), ("overall_rank", "int64")],
    "answers": [("answer_id", "string"), ("question_id", "string"), ("app", "string"), ("used_web", "string"),
                ("n_products", "int64"), ("n_links", "int64"), ("recommended_products", "string"), ("answer_text", "string")],
    "brand_mentions": [("answer_id", "string"), ("brand", "string"), ("best_rank", "int64")],
    "citations": [("answer_id", "string"), ("domain", "string"), ("site_type", "string"),
                  ("site_brand", "string"), ("url", "string")],
    "app_pairs": [("App pair", "string"), ("Brand overlap", "double", "0%"), ("Same #1 brand", "double", "0%")],
}
M_TYPE = {"string": "type text", "int64": "Int64.Type", "double": "type number"}
PCT, SIGNED = "0.0%", "+0.0%;-0.0%;0.0%"
MEASURES = {
    "brand_mentions": [
        ("Total Questions", "DISTINCTCOUNT(answers[question_id])", "#,0"),
        ("Total Answers", "COUNTROWS(answers)", "#,0"),
        ("Brands Recommended", "DISTINCTCOUNT(brand_mentions[brand])", "#,0"),
        ("Brand Mentions", "COUNTROWS(brand_mentions)", "#,0"),
        ("Avg Products per Answer", "AVERAGE(answers[n_products])", "0.0"),
        ("Mention Rate", "DIVIDE(DISTINCTCOUNT(brand_mentions[answer_id]), [Total Answers])", PCT),
        ("First Pick Rate", "DIVIDE(CALCULATE(DISTINCTCOUNT(brand_mentions[answer_id]), brand_mentions[best_rank] = 1), [Total Answers])", PCT),
        ("Indian Brand Share", 'DIVIDE(CALCULATE(COUNTROWS(brand_mentions), brands[origin] = "Indian"), COUNTROWS(brand_mentions))', PCT),
        ("Mention Rate Top10", "IF(NOT ISBLANK([Mention Rate]) && RANKX(ALLSELECTED(brands[brand]), [Mention Rate], , DESC, Dense) <= 10, [Mention Rate])", PCT),
        ("Heat Rate", "IF(MAX(brands[overall_rank]) <= 15, [Mention Rate])", "0%"),
        ("Top Brand", 'CONCATENATEX(TOPN(1, VALUES(brands[brand]), [Mention Rate], DESC), brands[brand], ", ")', None),
        ("Leader Mention Rate", "MAXX(VALUES(brands[brand]), [Mention Rate])", PCT),
        ("Web Search Rate", 'CALCULATE([Mention Rate], apps[search_mode] = "Web search")', PCT),
        ("Memory Rate", 'CALCULATE([Mention Rate], apps[search_mode] = "Memory")', PCT),
        ("Web minus Memory", "[Web Search Rate] - [Memory Rate]", SIGNED),
        ("Gap Top15", "IF(NOT ISBLANK([Web minus Memory]) && RANKX(ALLSELECTED(brands[brand]), ABS([Web minus Memory]), , DESC, Dense) <= 15, [Web minus Memory])", SIGNED),
        ("Favoured by Web Search", "IF([Gap Top15] > 0, [Gap Top15])", SIGNED),
        ("Favoured by Memory", "IF([Gap Top15] < 0, [Gap Top15])", SIGNED),
    ],
    "citations": [
        ("Total Citations", "COUNTROWS(citations)", "#,0"),
        ("Websites Cited", "DISTINCTCOUNT(citations[domain])", "#,0"),
        ("Brand Site Share", 'DIVIDE(CALCULATE(COUNTROWS(citations), citations[site_type] = "Brand website"), COUNTROWS(citations))', PCT),
        ("Citations Top8", "IF(NOT ISBLANK([Total Citations]) && RANKX(ALLSELECTED(citations[domain]), [Total Citations], , DESC, Dense) <= 8, [Total Citations])", "#,0"),
    ],
}
RELATIONSHIPS = [
    ("answers", "question_id", "questions", "question_id"),
    ("answers", "app", "apps", "app"),
    ("brand_mentions", "answer_id", "answers", "answer_id"),
    ("brand_mentions", "brand", "brands", "brand"),
    ("citations", "answer_id", "answers", "answer_id"),
]


def q(name):
    """Quote a TMDL object name when it has spaces or symbols."""
    return name if name.replace("_", "").isalnum() else "'" + name.replace("'", "''") + "'"


def table_tmdl(table):
    cols = TABLES[table]
    out = [f"table {q(table)}", f"\tlineageTag: {tag()}", ""]
    for name, expr, fmt in MEASURES.get(table, []):
        out.append(f"\tmeasure {q(name)} = {expr}")
        if fmt:
            out.append(f"\t\tformatString: {fmt}")
        out += [f"\t\tlineageTag: {tag()}", ""]
    for c in cols:
        name, dtype = c[0], c[1]
        out += [f"\tcolumn {q(name)}", f"\t\tdataType: {dtype}"]
        if len(c) > 2:
            out.append(f"\t\tformatString: {c[2]}")
        elif dtype == "int64":
            out.append("\t\tformatString: 0")
        out += [f"\t\tlineageTag: {tag()}", "\t\tsummarizeBy: none", f"\t\tsourceColumn: {name}", "",
                "\t\tannotation SummarizationSetBy = Automatic", ""]
    types = ", ".join(f'{{"{c[0]}", {M_TYPE[c[1]]}}}' for c in cols)
    out += [
        f"\tpartition {q(table)} = m",
        "\t\tmode: import",
        "\t\tsource =",
        "\t\t\t\tlet",
        f'\t\t\t\t\tSource = Csv.Document(File.Contents(DataFolder & "\\{table}.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),',
        '\t\t\t\t\t#"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),',
        f'\t\t\t\t\t#"Changed Types" = Table.TransformColumnTypes(#"Promoted Headers", {{{types}}})',
        "\t\t\t\tin",
        '\t\t\t\t\t#"Changed Types"',
        "",
        "\tannotation PBI_ResultType = Table",
        "",
    ]
    return "\n".join(out)


def build_model(folder):
    root = PBI / f"{NAME}.SemanticModel"
    write_json(root / "definition.pbism", {"version": "4.0", "settings": {}})
    d = root / "definition"
    write_text(d / "database.tmdl", "database\n\tcompatibilityLevel: 1601\n")
    write_text(d / "model.tmdl", "\n".join([
        "model Model",
        "\tculture: en-US",
        "\tdefaultPowerBIDataSourceVersion: powerBI_V3",
        "\tsourceQueryCulture: en-US",
        "\tdataAccessOptions",
        "\t\tlegacyRedirects",
        "\t\treturnErrorValuesAsNull",
        "",
        f"annotation PBI_QueryOrder = {json.dumps(['DataFolder', *TABLES])}",
        "",
        "annotation __PBI_TimeIntelligenceEnabled = 0",
        "",
        *[f"ref table {q(t)}" for t in TABLES],
        "",
    ]))
    write_text(d / "expressions.tmdl", "\n".join([
        f'expression DataFolder = "{folder}" meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true]',
        f"\tlineageTag: {tag()}",
        "",
        "\tannotation PBI_ResultType = Text",
        "",
    ]))
    write_text(d / "relationships.tmdl", "\n".join(
        f"relationship {tag()}\n\tfromColumn: {q(ft)}.{q(fc)}\n\ttoColumn: {q(tt)}.{q(tc)}\n" for ft, fc, tt, tc in RELATIONSHIPS))
    for t in TABLES:
        write_text(d / "tables" / f"{t}.tmdl", table_tmdl(t))


# ================================================================== 3. theme
def solid(c):
    return {"solid": {"color": c}}


THEME = {
    "name": "BeautyAI Dark",
    "dataColors": [ROSE, LAVENDER, GOLD, TEAL, CORAL, SKY, MAUVE, SLATE],
    "foreground": TEXT, "foregroundNeutralSecondary": MUTED, "foregroundNeutralTertiary": "#7D6C80",
    "background": PANEL, "backgroundLight": "#251A30", "backgroundNeutral": LINE,
    "tableAccent": ROSE, "good": TEAL, "neutral": GOLD, "bad": CORAL,
    "maximum": ROSE, "center": LAVENDER, "minimum": PANEL, "null": PANEL,
    "hyperlink": SKY, "visitedHyperlink": MAUVE,
    "textClasses": {
        "callout": {"fontSize": 28, "fontFace": "Segoe UI Semibold", "color": ROSE},
        "title": {"fontSize": 12, "fontFace": "Segoe UI Semibold", "color": TEXT},
        "header": {"fontSize": 11, "fontFace": "Segoe UI Semibold", "color": TEXT},
        "label": {"fontSize": 10, "fontFace": "Segoe UI", "color": MUTED},
    },
    "visualStyles": {
        "*": {"*": {
            "background": [{"show": True, "color": solid(PANEL), "transparency": 0}],
            "border": [{"show": True, "color": solid(LINE), "radius": 14, "width": 1}],
            "dropShadow": [{"show": False}],
            "visualHeader": [{"show": False}],
            "padding": [{"top": 12, "bottom": 10, "left": 14, "right": 14}],
            "title": [{"show": True, "fontColor": solid(TEXT), "fontSize": 12, "fontFamily": "Segoe UI Semibold"}],
            "subTitle": [{"fontColor": solid(MUTED), "fontSize": 9}],
            "categoryAxis": [{"labelColor": solid(MUTED), "fontSize": 9, "showAxisTitle": False, "gridlineShow": False}],
            "valueAxis": [{"show": False, "showAxisTitle": False, "gridlineShow": False, "labelColor": solid(MUTED)}],
            "labels": [{"show": True, "color": solid(TEXT), "fontSize": 9}],
            "legend": [{"labelColor": solid(MUTED), "fontSize": 9, "showTitle": False}],
        }},
        "page": {"*": {
            "background": [{"color": solid(BG), "transparency": 0}],
            "outspace": [{"color": solid(BG), "transparency": 0}],
        }},
        "card": {"*": {
            "labels": [{"color": solid(ROSE), "fontSize": 26, "fontFamily": "Segoe UI Semibold"}],
            "categoryLabels": [{"show": True, "color": solid(MUTED), "fontSize": 10}],
            "title": [{"show": False}],
        }},
        "textbox": {"*": {"title": [{"show": False}]}},
        "slicer": {"*": {
            "items": [{"fontColor": solid(TEXT), "background": solid(PANEL), "textSize": 10}],
            "header": [{"show": True, "fontColor": solid(MUTED), "textSize": 9}],
            "title": [{"show": False}],
        }},
        "tableEx": {"*": {
            "grid": [{"gridVertical": False, "gridHorizontal": True, "gridHorizontalColor": solid(LINE), "outlineColor": solid(LINE), "rowPadding": 4}],
            "columnHeaders": [{"fontColor": solid(MUTED), "backColor": solid(PANEL), "fontFamily": "Segoe UI Semibold", "fontSize": 9}],
            "values": [{"fontColorPrimary": solid(TEXT), "backColorPrimary": solid(PANEL), "fontColorSecondary": solid(TEXT),
                        "backColorSecondary": solid("#21172B"), "fontSize": 9}],
        }},
        "pivotTable": {"*": {
            "grid": [{"gridVertical": True, "gridVerticalColor": solid(BG), "gridHorizontal": True, "gridHorizontalColor": solid(BG),
                      "outlineColor": solid(LINE), "rowPadding": 5}],
            "columnHeaders": [{"fontColor": solid(MUTED), "backColor": solid(PANEL), "fontFamily": "Segoe UI Semibold", "fontSize": 9, "alignment": "Center"}],
            "rowHeaders": [{"fontColor": solid(TEXT), "backColor": solid(PANEL), "fontSize": 9}],
            "values": [{"fontColor": solid(TEXT), "fontSize": 9}],
            "subTotals": [{"rowSubtotals": False, "columnSubtotals": False}],
        }},
        "pageNavigator": {"*": {
            "fill": [{"$id": "default", "show": True, "fillColor": solid(PANEL), "transparency": 0},
                     {"$id": "hover", "show": True, "fillColor": solid("#2A1D36"), "transparency": 0},
                     {"$id": "selected", "show": True, "fillColor": solid(ROSE), "transparency": 0}],
            "text": [{"$id": "default", "show": True, "fontColor": solid(MUTED), "fontSize": 9, "fontFamily": "Segoe UI Semibold"},
                     {"$id": "selected", "show": True, "fontColor": solid("#FFFFFF"), "fontSize": 9, "fontFamily": "Segoe UI Semibold"}],
            "outline": [{"$id": "default", "show": True, "lineColor": solid(LINE), "weight": 1}],
            "shape": [{"tileShape": "rectangleRounded", "rectangleRoundedCurve": 14}],
        }},
    },
}


# ================================================================== 4. report pages (PBIR)
def lit(v):
    return {"expr": {"Literal": {"Value": v}}}


def colour(c):
    return {"solid": {"color": lit(f"'{c}'")}}


def col(entity, prop):
    return {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}


def meas(entity, prop):
    return {"Measure": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}


def ref(field):
    f = field["Column" if "Column" in field else "Measure"]
    return f"{f['Expression']['SourceRef']['Entity']}.{f['Property']}"


def proj(field, display=None):
    p = {"field": field, "queryRef": ref(field)}
    if display:
        p["displayName"] = display
    return p


def per_value_colours(field, mapping):
    """dataPoint colours fixed per category value (e.g. Indian = rose)."""
    return [{"properties": {"fill": colour(c)},
             "selector": {"data": [{"scopeId": {"Comparison": {"ComparisonKind": 0, "Left": field,
                                                               "Right": {"Literal": {"Value": f"'{v}'"}}}}}]}}
            for v, c in mapping.items()]


BM, CI = "brand_mentions", "citations"
PAGES_META = [("summary", "Summary"), ("aivsai", "AI vs AI"), ("categories", "Categories"),
              ("search", "Web vs memory"), ("explorer", "Explorer")]


class Page:
    def __init__(self, name, display):
        self.name, self.display, self.visuals, self.interactions = name, display, [], []

    def add(self, vtype, x, y, w, h, roles=None, title=None, sort=None, objects=None, container=None, extra=None):
        n = len(self.visuals)
        visual = {"visualType": vtype}
        if roles:
            visual["query"] = {"queryState": {r: {"projections": [p if "field" in p else proj(p) for p in fs]}
                                              for r, fs in roles.items()}}
            if sort:
                field, direction = sort
                visual["query"]["sortDefinition"] = {"sort": [{"field": field, "direction": direction}], "isDefaultSort": True}
        if objects:
            visual["objects"] = objects
        vco = dict(container or {})
        if title is not None:
            vco["title"] = [{"properties": {"show": lit("true"), "text": lit("'" + title.replace("'", "''") + "'")}}]
        if vco:
            visual["visualContainerObjects"] = vco
        if extra:
            visual.update(extra)
        visual["drillFilterOtherVisuals"] = True
        name = f"{self.name}_v{n:02d}"
        self.visuals.append({"$schema": VC_SCHEMA, "name": name,
                             "position": {"x": x, "y": y, "z": n * 1000, "height": h, "width": w, "tabOrder": n * 1000},
                             "visual": visual})
        return name

    # ---- building blocks
    def text(self, x, y, w, h, paragraphs, panel=False):
        """paragraphs: list of lists of (text, size, colour, bold)."""
        paras = [{"textRuns": [{"value": t, "textStyle": {"fontSize": s, "color": c,
                                                           **({"fontWeight": "bold"} if b else {}),
                                                           "fontFamily": "Segoe UI Semibold" if b else "Segoe UI"}}
                               for t, s, c, b in runs]} for runs in paragraphs]
        container = None if panel else {"background": [{"properties": {"show": lit("false")}}],
                                        "border": [{"properties": {"show": lit("false")}}],
                                        "padding": [{"properties": {k: lit("0D") for k in ("top", "bottom", "left", "right")}}]}
        return self.add("textbox", x, y, w, h, objects={"general": [{"properties": {"paragraphs": paras}}]}, container=container)

    def header(self, title, subtitle):
        self.text(20, 10, 720, 40, [[(title, "18pt", TEXT, True)]])
        self.text(20, 50, 720, 24, [[(subtitle, "10pt", MUTED, False)]])
        self.add("pageNavigator", 760, 20, 500, 36, container={"background": [{"properties": {"show": lit("false")}}],
                                                               "border": [{"properties": {"show": lit("false")}}]})

    def insight(self, x, y, w, h, items, footer=None):
        paras = [[("KEY FINDINGS", "9pt", ROSE, True)], [(" ", "6pt", TEXT, False)]]
        for head, body in items:
            paras += [[(head, "11pt", TEXT, True)], [(body, "9.5pt", MUTED, False)], [(" ", "6pt", TEXT, False)]]
        if footer:
            paras.append([(footer, "8pt", "#7D6C80", False)])
        return self.text(x, y, w, h, paras, panel=True)

    def card(self, x, y, w, h, measure, label=None):
        return self.add("card", x, y, w, h, roles={"Values": [proj(measure, label)]})

    def bar(self, x, y, w, h, category, values, title, sort=None, colour_hex=ROSE, tooltips=None, stacked=False, legend=False):
        roles = {"Category": [category], "Y": values if isinstance(values, list) else [values]}
        if tooltips:
            roles["Tooltips"] = tooltips
        objects = {"legend": [{"properties": {"show": lit("true" if legend else "false"), "position": lit("'Top'")}}]}
        if not stacked:
            objects["dataPoint"] = [{"properties": {"fill": colour(colour_hex)}}]
        first = roles["Y"][0]
        return self.add("barChart" if stacked else "clusteredBarChart", x, y, w, h, roles=roles, title=title,
                        sort=sort or (first if "field" not in first else first["field"], "Descending"), objects=objects)

    def slicer(self, x, y, w, h, field, header):
        return self.add("slicer", x, y, w, h, roles={"Values": [field]}, sort=(field, "Ascending"),
                        objects={"data": [{"properties": {"mode": lit("'Dropdown'")}}],
                                 "header": [{"properties": {"show": lit("true"), "text": lit(f"'{header}'"), "textSize": lit("8D")}}]},
                        container={"padding": [{"properties": {"top": lit("3D"), "bottom": lit("3D"), "left": lit("10D"), "right": lit("10D")}}]})

    def heatmap(self, x, y, w, h, rows, columns, value, title):
        objects = {
            "rowHeaders": [{"properties": {"fontSize": lit("11D")}}],
            "columnHeaders": [{"properties": {"fontSize": lit("10D")}}],
            "grid": [{"properties": {"rowPadding": lit("7D")}}],
            "values": [{"properties": {"fontSize": lit("11D")}}, {"properties": {"backColor": {"solid": {"color": {"expr": {"FillRule": {
                "Input": value,
                "FillRule": {"linearGradient2": {
                    "min": {"color": {"Literal": {"Value": f"'{PANEL}'"}}},
                    "max": {"color": {"Literal": {"Value": f"'{ROSE}'"}}},
                    "nullColoringStrategy": {"strategy": {"Literal": {"Value": "'asZero'"}}}}}}}}}}},
                "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}], "metadata": ref(value)}}],
            "subTotals": [{"properties": {"rowSubtotals": lit("false"), "columnSubtotals": lit("false")}}],
        }
        return self.add("pivotTable", x, y, w, h, roles={"Rows": [proj(rows, "Brand")], "Columns": [columns], "Values": [value]},
                        title=title, sort=(value, "Descending"), objects=objects)


def build_pages(ins):
    pages = []
    brand = col("brands", "brand")

    # ---------------------------------------------------------- 1. Summary
    p = Page(*PAGES_META[0])
    p.header("Which Indian beauty brands does AI recommend?",
             "100 real Indian shopper questions  •  asked to ChatGPT, Claude, Gemini & Perplexity  •  400 answers  •  Dec 2026")
    kpis = [("Total Answers", "AI answers analysed"), ("Brands Recommended", "Brands recommended"),
            ("Top Brand", "Most recommended brand"), ("Leader Mention Rate", "Leader's mention rate"),
            ("Indian Brand Share", "Indian brand share")]
    for i, (m, label) in enumerate(kpis):
        p.card(20 + i * 212, 82, 200, 92, meas(BM, m), label)
    p.slicer(1080, 82, 180, 44, col("apps", "app"), "App")
    p.slicer(1080, 130, 180, 44, col("questions", "language"), "Language")
    p.bar(20, 188, 600, 512, brand, meas(BM, "Mention Rate Top10"), "Top 10 brands  •  share of AI answers that mention them")
    p.add("donutChart", 632, 188, 310, 300, roles={"Category": [col("brands", "origin")], "Y": [meas(BM, "Brand Mentions")]},
          title="Where the recommended brands come from",
          objects={"labels": [{"properties": {"show": lit("true"), "labelStyle": lit("'Percent of total'"), "color": colour(TEXT)}}],
                   "legend": [{"properties": {"show": lit("true"), "position": lit("'Bottom'"), "fontSize": lit("8D")}}],
                   "dataPoint": per_value_colours(col("brands", "origin"), ORIGIN_COLOURS)})
    p.add("clusteredColumnChart", 632, 500, 310, 200, roles={"Category": [col("apps", "app")], "Y": [meas(BM, "Avg Products per Answer")]},
          title="Products named per answer", sort=(meas(BM, "Avg Products per Answer"), "Descending"),
          objects={"dataPoint": [{"properties": {"fill": colour(LAVENDER)}}]})
    p.insight(954, 188, 306, 512, [ins["lead"], ins["indian"], ins["agree"], ins["web"]],
              "Method: 100 questions x 4 apps, each asked once. ChatGPT & Perplexity searched the web; Claude & Gemini answered from memory.")
    pages.append(p)

    # ---------------------------------------------------------- 2. AI vs AI
    p = Page(*PAGES_META[1])
    p.header("AI vs AI: same question, different brands", "How often each app mentions the top 15 brands, and how much the apps agree")
    p.heatmap(20, 82, 500, 618, brand, col("apps", "app"), meas(BM, "Heat Rate"),
              "% of each app's answers mentioning the brand (top 15)")
    p.add("tableEx", 532, 82, 728, 222,
          roles={"Values": [col("app_pairs", "App pair"), col("app_pairs", "Brand overlap"), col("app_pairs", "Same #1 brand")]},
          title="Agreement on the same question", sort=(col("app_pairs", "Brand overlap"), "Descending"))
    p.add("hundredPercentStackedBarChart", 532, 316, 400, 384,
          roles={"Category": [col("apps", "app")], "Series": [col("brands", "origin")], "Y": [meas(BM, "Brand Mentions")]},
          title="Brand origin mix by app",
          objects={"legend": [{"properties": {"show": lit("true"), "position": lit("'Top'"), "fontSize": lit("8D")}}],
                   "dataPoint": per_value_colours(col("brands", "origin"), ORIGIN_COLOURS)})
    p.insight(944, 316, 316, 384, [ins["pairs"], ins["origin_app"]])
    pages.append(p)

    # ---------------------------------------------------------- 3. Categories
    p = Page(*PAGES_META[2])
    p.header("Who owns each shelf?", "Share of answers mentioning each brand, by product category")
    heat = p.heatmap(20, 82, 760, 618, brand, col("questions", "category"), meas(BM, "Heat Rate"),
                     "Category heatmap (top 15 brands)")
    sl = p.slicer(792, 82, 468, 56, col("questions", "category"), "Pick a category")
    p.bar(792, 150, 468, 290, brand, meas(BM, "Mention Rate Top10"), "Top 10 brands in the selected category")
    p.add("tableEx", 792, 452, 468, 248,
          roles={"Values": [proj(col("questions", "category"), "Category"), proj(meas(BM, "Top Brand"), "Winning brand"),
                            proj(meas(BM, "Leader Mention Rate"), "Mentioned in")]},
          title="Winner in every category", sort=(meas(BM, "Leader Mention Rate"), "Descending"),
          objects={"total": [{"properties": {"totals": lit("false")}}]})
    p.interactions.append({"source": sl, "target": heat, "type": "NoFilter"})
    pages.append(p)

    # ---------------------------------------------------------- 4. Search vs memory
    p = Page(*PAGES_META[3])
    p.header("Does searching the web change the recommendation?",
             "ChatGPT & Perplexity searched the web; Claude & Gemini answered from memory")
    p.bar(20, 82, 620, 618, brand, [proj(meas(BM, "Favoured by Web Search")), proj(meas(BM, "Favoured by Memory"))],
          "Mention-rate gap: web-search apps minus memory apps (top 15 brands)", stacked=True, legend=True,
          tooltips=[proj(meas(BM, "Gap Top15"), "Gap")], sort=(meas(BM, "Gap Top15"), "Descending"))
    for i, (m, label) in enumerate([("Total Citations", "Links cited"), ("Websites Cited", "Different websites"),
                                    ("Brand Site Share", "Links to brands' own sites")]):
        p.card(652 + i * 206, 82, 196, 92, meas(CI, m), label)
    p.add("donutChart", 652, 186, 300, 236, roles={"Category": [col("citations", "site_type")], "Y": [meas(CI, "Total Citations")]},
          title="What kind of sites get cited",
          objects={"labels": [{"properties": {"show": lit("true"), "labelStyle": lit("'Percent of total'"), "color": colour(TEXT)}}],
                   "legend": [{"properties": {"show": lit("true"), "position": lit("'Bottom'"), "fontSize": lit("8D")}}],
                   "dataPoint": per_value_colours(col("citations", "site_type"), SITE_COLOURS)})
    p.insight(964, 186, 296, 236, [ins["gap"]])
    p.bar(652, 434, 608, 266, col("citations", "domain"), meas(CI, "Citations Top8"), "Most-cited websites (top 8)", colour_hex=GOLD)
    pages.append(p)

    # ---------------------------------------------------------- 5. Answer explorer
    p = Page(*PAGES_META[4])
    p.header("Answer explorer", "Browse every question and what each app recommended")
    p.slicer(20, 82, 300, 56, col("questions", "category"), "Category")
    p.slicer(332, 82, 300, 56, col("apps", "app"), "App")
    p.slicer(644, 82, 300, 56, col("questions", "language"), "Language")
    p.slicer(956, 82, 304, 56, col("apps", "search_mode"), "Search mode")
    p.add("tableEx", 20, 150, 1240, 550,
          roles={"Values": [proj(col("questions", "question"), "Shopper question"), proj(col("answers", "app"), "App"),
                            proj(col("answers", "recommended_products"), "Recommended products (in order)")]},
          title="Questions and recommendations", sort=(col("questions", "question"), "Ascending"),
          objects={"values": [{"properties": {"wordWrap": lit("true")}}],
                   "columnHeaders": [{"properties": {"wordWrap": lit("true")}}],
                   "columnWidth": [{"properties": {"value": lit(f"{w}D")}, "selector": {"metadata": m}}
                                   for m, w in [("questions.question", 360), ("answers.app", 90), ("answers.recommended_products", 730)]]})
    pages.append(p)
    return pages


def build_report(pages):
    root = PBI / f"{NAME}.Report"
    write_json(root / "definition.pbir", {"version": "4.0", "datasetReference": {"byPath": {"path": f"../{NAME}.SemanticModel"}}})
    d = root / "definition"
    base_src = ROOT / "src" / "assets" / "CY24SU10.json"
    base_dst = root / "StaticResources" / "SharedResources" / "BaseThemes" / "CY24SU10.json"
    base_dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(base_src, base_dst)
    write_json(root / "StaticResources" / "RegisteredResources" / "BeautyAIDark.json", THEME)
    write_json(d / "version.json", {"$schema": f"{SCHEMA}/versionMetadata/1.0.0/schema.json", "version": "2.0.0"})
    write_json(d / "report.json", {
        "$schema": f"{SCHEMA}/report/1.3.0/schema.json",
        "themeCollection": {
            "baseTheme": {"name": "CY24SU10", "reportVersionAtImport": "5.61", "type": "SharedResources"},
            "customTheme": {"name": "BeautyAIDark.json", "reportVersionAtImport": "5.61", "type": "RegisteredResources"},
        },
        "layoutOptimization": "None",
        "resourcePackages": [
            {"name": "SharedResources", "type": "SharedResources",
             "items": [{"name": "CY24SU10", "path": "BaseThemes/CY24SU10.json", "type": "BaseTheme"}]},
            {"name": "RegisteredResources", "type": "RegisteredResources",
             "items": [{"name": "BeautyAIDark.json", "path": "BeautyAIDark.json", "type": "CustomTheme"}]},
        ],
        "settings": {"useStylableVisualContainerHeader": True, "defaultDrillFilterOtherVisuals": True,
                     "allowChangeFilterTypes": True, "useEnhancedTooltips": True},
    })
    write_json(d / "pages" / "pages.json", {"$schema": f"{SCHEMA}/pagesMetadata/1.0.0/schema.json",
                                            "pageOrder": [p.name for p in pages], "activePageName": pages[0].name})
    for p in pages:
        page = {"$schema": f"{SCHEMA}/page/1.4.0/schema.json", "name": p.name, "displayName": p.display,
                "displayOption": "FitToPage", "height": 720, "width": 1280}
        if p.interactions:
            page["visualInteractions"] = p.interactions
        write_json(d / "pages" / p.name / "page.json", page)
        for v in p.visuals:
            write_json(d / "pages" / p.name / "visuals" / v["name"] / "visual.json", v)


def current_folder():
    """Keep the DataFolder you set in Power BI, so a rebuild doesn't break your refresh."""
    f = PBI / f"{NAME}.SemanticModel" / "definition" / "expressions.tmdl"
    if f.exists():
        line = f.read_text(encoding="utf-8").splitlines()[0]
        if line.startswith("expression DataFolder = \""):
            return line.split('"')[1]
    return DEFAULT_FOLDER


def main():
    folder = current_folder()
    for old in [PBI_DATA, PBI / f"{NAME}.SemanticModel", PBI / f"{NAME}.Report"]:  # keep HOW_TO_OPEN.md
        if old.exists():
            shutil.rmtree(old)
    build_data()
    build_model(folder)
    pages = build_pages(insights())
    build_report(pages)
    write_json(PBI / f"{NAME}.pbip", {"version": "1.0", "artifacts": [{"report": {"path": f"{NAME}.Report"}}],
                                      "settings": {"enableAutoRecovery": True}})
    write_text(PBI / ".gitignore", "**/.pbi/localSettings.json\n**/.pbi/cache.abf\n")
    print(f"Built {PBI}  ({sum(len(p.visuals) for p in pages)} visuals on {len(pages)} pages, DataFolder = {folder})")


if __name__ == "__main__":
    main()
