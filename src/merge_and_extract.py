"""
Step 1 + 2: merge the 4 apps' answers and pull out brands.

Reads:
  data/questions.csv          - the 100 questions with their tags
  data/raw/<app>_all.txt      - what you copied from each app (CSV text)
  data/brands.csv             - brand dictionary: brand, origin, aliases (";"-separated)

Writes:
  data/answers.csv            - one row per (question, app): 400 rows
  data/mentions.csv           - one row per recommended product, with its rank and brand
  data/unmatched.csv          - products no brand matched (add them to brands.csv and re-run)

Run from the project folder:  python src/merge_and_extract.py
"""
import csv
import io
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
APPS = ["chatgpt", "claude", "gemini", "perplexity"]
APP_LABEL = {"chatgpt": "ChatGPT", "claude": "Claude", "gemini": "Gemini", "perplexity": "Perplexity"}
COLS = ["question_id", "answer_text", "recommended_products", "cited_links"]


def norm(text):
    """Lowercase, drop accents (é -> e), tidy spaces, drop leading slashes like '/PHD/'."""
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    text = re.sub(r"\s+", " ", text.lower()).strip()
    return text.lstrip("/ ")


def load_questions():
    with open(DATA / "questions.csv", encoding="utf-8-sig") as f:
        return {r["question_id"]: r for r in csv.DictReader(f)}


def load_raw(app):
    """Parse one app's pasted CSV. Skips repeated header lines and keeps only the 4 real columns."""
    text = (DATA / "raw" / f"{app}_all.txt").read_text(encoding="utf-8-sig")
    rows = {}
    for r in csv.reader(io.StringIO(text)):
        if not r or not r[0].strip() or r[0].strip() == "question_id":
            continue
        r = (r + [""] * 4)[:4]  # fixes rows with an extra empty column
        qid = r[0].strip()
        if qid in rows:
            print(f"  warning: {app} has {qid} twice, keeping the first one")
            continue
        rows[qid] = dict(zip(COLS, [c.strip() for c in r]))
    return rows


def load_brands():
    aliases = []  # (normalised alias, brand, origin)
    with open(DATA / "brands.csv", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            for a in r["aliases"].split(";"):
                if a.strip():
                    aliases.append((norm(a), r["brand"], r["origin"]))
    aliases.sort(key=lambda x: len(x[0]), reverse=True)  # longest alias wins
    return aliases


def find_brand(product, aliases):
    """Brand names come first in product names, so match the start; fall back to anywhere in the name."""
    p = norm(product)
    for a, brand, origin in aliases:
        if re.match(re.escape(a) + r"(\W|$)", p):
            return brand, origin, "start"
    for a, brand, origin in aliases:
        if re.search(r"(^|\W)" + re.escape(a) + r"(\W|$)", p):
            return brand, origin, "inside"
    return "", "", "none"


def split_list(text):
    return [x.strip() for x in text.split("|") if x.strip()]


def main():
    questions = load_questions()
    aliases = load_brands()
    answers, mentions, unmatched = [], [], {}

    for app in APPS:
        raw = load_raw(app)
        missing = set(questions) - set(raw)
        extra = set(raw) - set(questions)
        print(f"{APP_LABEL[app]:<11} answers: {len(raw)}  missing: {sorted(missing) or 'none'}  unknown ids: {sorted(extra) or 'none'}")

        for qid, q in questions.items():
            r = raw.get(qid)
            if not r:
                continue
            products = split_list(r["recommended_products"])
            links = split_list(r["cited_links"])
            answers.append({
                "question_id": qid, "app": APP_LABEL[app],
                "category": q["category"], "skin_type": q["skin_type"], "budget": q["budget"], "language": q["language"],
                "used_web": "yes" if links else "no",
                "n_products": len(products), "n_links": len(links),
                "answer_text": r["answer_text"], "recommended_products": r["recommended_products"], "cited_links": r["cited_links"],
            })
            for rank, product in enumerate(products, start=1):
                brand, origin, how = find_brand(product, aliases)
                mentions.append({
                    "question_id": qid, "app": APP_LABEL[app], "category": q["category"], "language": q["language"],
                    "rank": rank, "product": product, "brand": brand, "brand_origin": origin, "match": how,
                })
                if not brand:
                    unmatched.setdefault(product, []).append(f"{APP_LABEL[app]}:{qid}")

    write(DATA / "answers.csv", answers)
    write(DATA / "mentions.csv", mentions)
    write(DATA / "unmatched.csv", [{"product": p, "seen_in": " ".join(v)} for p, v in sorted(unmatched.items())],
          fields=["product", "seen_in"])

    matched = sum(1 for m in mentions if m["brand"])
    inside = [m for m in mentions if m["match"] == "inside"]
    print(f"\nanswers: {len(answers)}   product mentions: {len(mentions)}   matched to a brand: {matched} ({matched / len(mentions):.1%})")
    print(f"unmatched products: {len(unmatched)}  -> data/unmatched.csv")
    print(f"matched by a word inside the name (worth a glance): {len(inside)}")
    for m in inside:
        print(f"   {m['app']}:{m['question_id']}  '{m['product']}' -> {m['brand']}")


def write(path, rows, fields=None):
    fields = fields or (list(rows[0].keys()) if rows else [])
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
