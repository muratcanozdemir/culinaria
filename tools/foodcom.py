#!/usr/bin/env python3
"""Make data/foodcom_totals.csv: for a few of Food.com's cuisine labels, how many of its recipes use each ingredient.

Only totals are written, under CulinaryDB's ingredient names, never the recipes themselves: the source states no licence.

python3 -I tools/foodcom.py [parsed_recipes.csv]     (downloads about 680 MB if no file is given)
"""
import csv, functools, json, re, sys, tempfile, urllib.request
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = "https://huggingface.co/datasets/Karo8870/food.com-parsed-dataset/resolve/main/parsed_recipes.csv"
WANTED = ["Turkish", "Spanish", "Iraqi", "Pakistani", "Russian"]
# A recipe labelled with a second cuisine, one of these or one of those above, is left out: it is not clearly either.
OTHERS = """Russian Polish Hungarian Czech Austrian German Swiss Dutch Belgian Swedish Norwegian Danish Finnish Icelandic
Scottish Welsh Greek Spanish Portuguese Lebanese Iraqi Palestinian Egyptian Moroccan Ethiopian Nigerian Sudanese Somalian
South_African Indian Pakistani Nepalese Georgian Chinese Japanese Korean Mongolian Thai Vietnamese Indonesian Malaysian
Cambodian Filipino Mexican Guatemalan Cuban Puerto_Rican Peruvian Brazilian Chilean Colombian Venezuelan Ecuadorean
Costa_Rican Hawaiian Polynesian"""
OTHERS = {c.replace("_", " ") for c in OTHERS.split()}
# Food.com wording first, CulinaryDB name second; None drops it. The first match wins.
ALIAS = [(r"olive oil", "olive"), (r"sunflower oil", "sunflower"), (r"(vegetable|salad|cooking) oil|^oil$", "vegetable oil"),
         (r"peanut butter", "peanut butter"), (r"coconut milk", "coconut milk"), (r"buttermilk", "buttermilk"),
         (r"(bell|green|sweet|red) pepper(?!.*flake)s?$", "capsicum"), (r"chil[ei]|cayenne|pepper flake", "chili pepper"),
         (r"black pepper|peppercorn|salt (and|&|\\u0026) .*pepper|salt and pepper", "pepper"), (r"\bsalt\b", "salt"),
         (r"yogh?urt", "yogurt"), (r"red onion", "onion red"), (r"green onion|spring onion", "scallion"),
         (r"cheese|feta|parmesan|mozzarella|ricotta", "cheese"), (r"noodle|orzo|vermicelli", "pasta"),
         (r"corn ?starch", "cornstarch"), (r"corn ?meal|corn ?flour", "cornflour"), (r"aubergine", "eggplant"),
         (r"courgette", "zucchini"), (r"chick ?pea|garbanzo", "chickpea"), (r"pine ?nut", "pine"), (r"ph?yllo|filo", "phyllo"),
         (r"molasses", "molass"), (r"tahini", "sesame")]

with open(ROOT / "data" / "edgelist.csv", newline="", encoding="utf-8") as f:
    known = {r["ingredient"] for r in csv.DictReader(f, delimiter=";")}
assert not {n for _, n in ALIAS} - known, {n for _, n in ALIAS} - known

PATTERNS = [(re.compile(p), to) for p, to in ALIAS]
NAMES = [(k, re.compile(rf"\b{re.escape(k)}(e?s)?\b")) for k in known]

@functools.lru_cache(maxsize=None)
def common(name):
    for pattern, to in PATTERNS:
        if pattern.search(name):
            return to
    hits = [k for k, pattern in NAMES if k in name and pattern.search(name)]
    return max(hits, key=lambda k: (len(k), k)) if hits else None

if len(sys.argv) > 1:
    path = Path(sys.argv[1])
else:
    path = Path(tempfile.mkdtemp()) / "parsed_recipes.csv"
    urllib.request.urlretrieve(SOURCE, path)

csv.field_size_limit(10**9)
seen, totals = {c: set() for c in WANTED}, {c: Counter() for c in WANTED}
missed, mapped, total = Counter(), 0, 0
with open(path, newline="", encoding="utf-8") as f:
    for row in csv.DictReader(f):
        tags = set(json.loads(row["tags"] or "[]")) | {row["RecipeCategory"]}
        labels = tags & (OTHERS | set(WANTED))
        if len(labels) != 1 or not labels <= set(WANTED):
            continue
        cuisine = labels.pop()
        names = [i["name"].strip().lower() for i in json.loads(row["ingredients"] or "[]") if i.get("name")]
        to = {n: common(n) for n in names}
        english = sorted(set(to.values()) - {None})
        key = (row["name"].lower(), tuple(english))
        if len(english) < 2 or key in seen[cuisine]:
            continue
        seen[cuisine].add(key)
        total += len(to)
        mapped += sum(v is not None for v in to.values())
        missed.update(n for n, v in to.items() if v is None)
        totals[cuisine].update(english)

with open(ROOT / "data" / "foodcom_totals.csv", "w", newline="", encoding="utf-8") as f:
    out = csv.writer(f, delimiter=";", lineterminator="\n")
    out.writerow(["cuisine", "ingredient", "recipes"])
    for c in WANTED:
        out.writerow([c, "(all)", len(seen[c])])
        out.writerows([c, g, n] for g, n in sorted(totals[c].items()))
print({c: len(seen[c]) for c in WANTED}, "recipes kept;", f"{mapped / total:.0%} of ingredient uses mapped")
print("not mapped:", missed.most_common(12))
