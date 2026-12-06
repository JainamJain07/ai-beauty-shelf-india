"""
Step 4: turn data/answers.csv + data/mentions.csv into the findings.

Fairness rule: apps list different numbers of products (Gemini ~3, Perplexity ~5),
so every number is worked out per app and a brand counts once per answer.

Writes CSVs into data/analysis/ and a plain-text summary to data/analysis/summary.txt
Run from the project folder:  python src/analyze.py
"""
import csv
import re
import unicodedata
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT = DATA / "analysis"
APPS = ["ChatGPT", "Claude", "Gemini", "Perplexity"]
WEB_APPS = ["ChatGPT", "Perplexity"]      # cited websites = searched the web
MEMORY_APPS = ["Claude", "Gemini"]        # no citations = answered from memory
RETAILERS = {"nykaa.com", "purplle.com", "tirabeauty.com", "amazon.in", "flipkart.com", "1mg.com", "smytten.com"}


def read(name):
    with open(DATA / name, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def write(name, rows):
    OUT.mkdir(exist_ok=True)
    with open(OUT / name, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def norm(t):
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", t.lower())


def pct(x):
    return round(100 * x, 1)


def main():
    answers = read("answers.csv")
    mentions = read("mentions.csv")
    brands = {r["brand"]: r for r in read("brands.csv")}
    origin = {b: r["origin"] for b, r in brands.items()}
    lines = []  # summary text

    # ---- per answer: the brands in it (once each) and each brand's best rank ----
    per_answer = defaultdict(dict)  # (app, qid) -> {brand: best rank}
    for m in mentions:
        key, b, r = (m["app"], m["question_id"]), m["brand"], int(m["rank"])
        per_answer[key][b] = min(r, per_answer[key].get(b, 99))
    n_answers = Counter(a["app"] for a in answers)
    qinfo = {a["question_id"]: a for a in answers}

    # ---- 0. automatic sanity check: does each brand actually appear in the answer text? ----
    text = {(a["app"], a["question_id"]): norm(a["answer_text"]) for a in answers}
    found = total = 0
    for key, bs in per_answer.items():
        for b in bs:
            if b.startswith("Generic"):
                continue
            aliases = [norm(x) for x in brands[b]["aliases"].split(";") if x.strip()]
            total += 1
            found += any(a.lstrip("/") in text[key] for a in aliases)
    lines.append(f"Check: {found}/{total} extracted brands ({pct(found / total)}%) also appear in the answer text itself.\n")

    # ---- 1. leaderboard per app + overall ----
    stats = defaultdict(lambda: defaultdict(Counter))  # brand -> app -> counters
    for (app, qid), bs in per_answer.items():
        for b, r in bs.items():
            s = stats[b][app]
            s["mentioned"] += 1
            s["top3"] += r <= 3
            s["first"] += r == 1
    board = []
    for b, by_app in stats.items():
        row = {"brand": b, "origin": origin.get(b, "")}
        rates = []
        for app in APPS:
            s, n = by_app[app], n_answers[app]
            row[f"{app}_mention_%"] = pct(s["mentioned"] / n)
            row[f"{app}_top3_%"] = pct(s["top3"] / n)
            row[f"{app}_first_%"] = pct(s["first"] / n)
            rates.append(s["mentioned"] / n)
        row["avg_mention_%"] = pct(sum(rates) / len(APPS))          # each app weighs the same
        row["avg_first_%"] = pct(sum(by_app[a]["first"] / n_answers[a] for a in APPS) / len(APPS))
        row["apps_mentioning"] = sum(by_app[a]["mentioned"] > 0 for a in APPS)
        board.append(row)
    board.sort(key=lambda r: (-r["avg_mention_%"], -r["avg_first_%"]))
    for i, r in enumerate(board, 1):
        r["overall_rank"] = i
    write("leaderboard.csv", board)

    lines.append("OVERALL TOP 10 (share of answers mentioning the brand, averaged across the 4 apps)")
    for r in board[:10]:
        per = "  ".join(f"{a} {r[f'{a}_mention_%']}%" for a in APPS)
        lines.append(f"  {r['overall_rank']:>2}. {r['brand']:<16} {r['avg_mention_%']:>5}%  | #1 pick {r['avg_first_%']}%  | {per}")

    lines.append("\nEACH APP'S TOP 5 (share of its answers mentioning the brand)")
    per_app_rows = []
    for app in APPS:
        top = sorted(board, key=lambda r: (-r[f"{app}_mention_%"], -r[f"{app}_first_%"]))[:10]
        for i, r in enumerate(top, 1):
            per_app_rows.append({"app": app, "rank": i, "brand": r["brand"], "origin": r["origin"],
                                 "mention_%": r[f"{app}_mention_%"], "top3_%": r[f"{app}_top3_%"], "first_%": r[f"{app}_first_%"]})
        lines.append(f"  {app:<11}: " + ", ".join(f"{r['brand']} {r[f'{app}_mention_%']}%" for r in top[:5]))
    write("top_brands_per_app.csv", per_app_rows)

    # ---- 2. category winners ----
    cat_counts = defaultdict(Counter)
    cat_first = defaultdict(Counter)
    cat_n = Counter()
    for (app, qid), bs in per_answer.items():
        c = qinfo[qid]["category"]
        cat_n[c] += 1
        for b, r in bs.items():
            cat_counts[c][b] += 1
            cat_first[c][b] += r == 1
    cat_rows = []
    lines.append("\nCATEGORY WINNERS (share of answers in that category, all apps together)")
    for c in sorted(cat_n):
        top = sorted(cat_counts[c], key=lambda b: (-cat_counts[c][b], -cat_first[c][b]))[:5]
        for i, b in enumerate(top, 1):
            cat_rows.append({"category": c, "rank": i, "brand": b, "origin": origin.get(b, ""),
                             "mention_%": pct(cat_counts[c][b] / cat_n[c]), "first_pick_%": pct(cat_first[c][b] / cat_n[c])})
        lines.append(f"  {c:<12}: " + ", ".join(f"{b} {pct(cat_counts[c][b] / cat_n[c])}%" for b in top[:3]))
    write("category_winners.csv", cat_rows)

    # ---- 3. do the apps agree? overlap of brands for the same question ----
    pair_rows = []
    lines.append("\nAGREEMENT (avg overlap of brands for the same question; 100% = identical brand lists)")
    qids = sorted({q for _, q in per_answer})
    for a1, a2 in combinations(APPS, 2):
        scores = []
        for q in qids:
            s1, s2 = set(per_answer[(a1, q)]), set(per_answer[(a2, q)])
            if s1 or s2:
                scores.append(len(s1 & s2) / len(s1 | s2))
        same_first = sum(min(per_answer[(a1, q)], key=per_answer[(a1, q)].get) == min(per_answer[(a2, q)], key=per_answer[(a2, q)].get)
                         for q in qids if per_answer[(a1, q)] and per_answer[(a2, q)])
        pair_rows.append({"app_1": a1, "app_2": a2, "avg_overlap_%": pct(sum(scores) / len(scores)),
                          "same_first_brand_%": pct(same_first / len(qids))})
    for r in sorted(pair_rows, key=lambda r: -r["avg_overlap_%"]):
        lines.append(f"  {r['app_1']} vs {r['app_2']:<11}: {r['avg_overlap_%']}% overlap, same #1 brand in {r['same_first_brand_%']}% of questions")
    write("app_agreement.csv", pair_rows)
    all4 = sum(1 for q in qids if set.intersection(*[set(per_answer[(a, q)]) for a in APPS]))
    lines.append(f"  Questions where all 4 apps named at least one common brand: {all4}/{len(qids)}")

    # ---- 4. Indian vs global vs Korean, per app and per language ----
    origin_rows = []
    lines.append("\nBRAND ORIGIN SHARE (share of brand mentions, each brand once per answer)")
    groups = [(app, lang) for app in APPS for lang in ["all", "en", "hinglish"]]
    for app, lang in groups:
        c = Counter()
        for (ap, q), bs in per_answer.items():
            if ap == app and (lang == "all" or qinfo[q]["language"] == lang):
                for b in bs:
                    c[origin.get(b, "Unknown")] += 1
        n = sum(c.values())
        row = {"app": app, "language": lang, "brand_mentions": n}
        for o in ["Indian", "Global", "Korean", "Unknown", "Generic"]:
            row[f"{o}_%"] = pct(c[o] / n) if n else 0
        origin_rows.append(row)
        if lang == "all":
            lines.append(f"  {app:<11}: Indian {row['Indian_%']}%  Global {row['Global_%']}%  Korean {row['Korean_%']}%")
    write("origin_share.csv", origin_rows)

    lines.append("\nENGLISH vs HINGLISH (Indian-brand share)")
    for app in APPS:
        en = next(r for r in origin_rows if r["app"] == app and r["language"] == "en")
        hi = next(r for r in origin_rows if r["app"] == app and r["language"] == "hinglish")
        lines.append(f"  {app:<11}: English {en['Indian_%']}%  ->  Hinglish {hi['Indian_%']}%")

    # ---- 5. web search vs memory: which brands each group favours ----
    def group_rate(b, group):
        return sum(stats[b][a]["mentioned"] / n_answers[a] for a in group) / len(group)
    gap_rows = []
    for b in stats:
        w, m = group_rate(b, WEB_APPS), group_rate(b, MEMORY_APPS)
        gap_rows.append({"brand": b, "origin": origin.get(b, ""), "web_apps_mention_%": pct(w),
                         "memory_apps_mention_%": pct(m), "gap_points": pct(w - m)})
    gap_rows.sort(key=lambda r: -r["gap_points"])
    write("web_vs_memory.csv", gap_rows)
    lines.append("\nWEB SEARCH (ChatGPT, Perplexity) vs MEMORY (Claude, Gemini): biggest differences")
    lines.append("  Favoured by web-search apps: " + ", ".join(f"{r['brand']} +{r['gap_points']}" for r in gap_rows[:5]))
    lines.append("  Favoured by memory apps:     " + ", ".join(f"{r['brand']} {r['gap_points']}" for r in gap_rows[::-1][:5]))

    # ---- 6. cited websites ----
    dom = Counter()
    dom_app = defaultdict(Counter)
    alias_list = [(norm(a).replace(" ", "").replace("'", "").replace("&", "and"), b)
                  for b, r in brands.items() for a in r["aliases"].split(";") if len(a.strip()) > 3]
    for a in answers:
        for link in [x.strip() for x in a["cited_links"].split("|") if x.strip()]:
            d = urlparse(link if "://" in link else "https://" + link).netloc.lower().removeprefix("www.")
            if d:
                dom[d] += 1
                dom_app[d][a["app"]] += 1
    site_rows = []
    for d, n in dom.most_common():
        # retailers that also sell their own label count as shops, not brand sites
        owner = "" if d in RETAILERS else next((b for a, b in alias_list if a and a in d.replace("-", "")), "")
        site_rows.append({"domain": d, "citations": n, "brand_owned": owner,
                          **{f"{a}": dom_app[d][a] for a in WEB_APPS}})
    write("cited_websites.csv", site_rows)
    total_cites = sum(dom.values())
    brand_cites = sum(r["citations"] for r in site_rows if r["brand_owned"])
    lines.append(f"\nCITED WEBSITES: {total_cites} citations across {len(dom)} websites "
                 f"({pct(brand_cites / total_cites)}% point to a brand's own website)")
    lines.append("  Most cited: " + ", ".join(f"{r['domain']} ({r['citations']})" for r in site_rows[:8]))

    # ---- 7. answer size, so readers see why we compare within each app ----
    lines.append("\nANSWER SIZE")
    for app in APPS:
        rows = [a for a in answers if a["app"] == app]
        lines.append(f"  {app:<11}: {sum(int(r['n_products']) for r in rows) / len(rows):.1f} products per answer, "
                     f"{sum(r['used_web'] == 'yes' for r in rows)}% of answers cite websites")

    summary = "\n".join(lines)
    (OUT / "summary.txt").write_text(summary, encoding="utf-8")
    print(summary)


if __name__ == "__main__":
    main()
