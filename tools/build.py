#!/usr/bin/env python3
"""Build data.js from the CSV files in data/. Standard library only:  python3 -I tools/build.py"""
import csv, json, math, random
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORDS = {"olive": "olive oil", "sunflower": "sunflower oil"}
PANTRY = {"salt", "water", "pepper"}   # in everything, so they never label a branch
RESAMPLES, STABLE = 100, 80
SKIP = {"misc_central_american", "misc_dutch", "misc_belgian"}   # too few recipes
NAMES = {"american": "US American", "british_isles": "British Isles", "middle_east": "Middle Eastern",
         "misc_portuguese": "Portuguese", "south_east_asia": "Southeast Asian", "australasian": "Australasian",
         "central_european": "Central European", "spanish_again": "Second Spanish", "turkish": "Turkish", "east_european": "Eastern European", "south_american": "South American"}
ALPHA = 0.1

recipes, cuisine_of, type_of = defaultdict(set), {}, {}
with open(ROOT / "data" / "edgelist.csv", newline="", encoding="utf-8") as f:
    for row in csv.DictReader(f, delimiter=";"):
        if row["cuisine"] in SKIP:
            continue
        recipes[row["id"]].add(row["ingredient"])
        cuisine_of[row["id"]] = row["cuisine"]
        type_of[row["ingredient"]] = row["category"]

ingredients = sorted(type_of)
dish = {}
with open(ROOT / "data" / "turkish.csv", newline="", encoding="utf-8") as f:
    for row in csv.DictReader(f, delimiter=";"):
        recipes[row["id"]].add(row["ingredient"])
        cuisine_of[row["id"]] = "turkish"
        dish[row["id"]] = row["dish"]
# Food.com's labels, each only ever added on its own. Only their totals are kept, so stand-in recipes are dealt from them,
# each ingredient on its own. Shares and likeness come out exact; the resampling that decides which forks to merge is
# approximate for these.
FOODCOM = {"Turkish": "turkish", "Spanish": "spanish_again", "Iraqi": "iraqi", "Pakistani": "pakistani", "Russian": "russian"}
ADDED = set(FOODCOM.values())
totals = defaultdict(dict)
with open(ROOT / "data" / "foodcom_totals.csv", newline="", encoding="utf-8") as f:
    for row in csv.DictReader(f, delimiter=";"):
        totals[row["cuisine"]][row["ingredient"]] = int(row["recipes"])
foodcom = {}
for label, c in FOODCOM.items():
    foodcom[label] = keys = [f"fc-{c}-{i}" for i in range(totals[label].pop("(all)"))]
    for k in keys:
        recipes[k], cuisine_of[k] = set(), c
    deal = random.Random(0)
    for g, n in sorted(totals[label].items()):
        for k in deal.sample(keys, n):
            recipes[k].add(g)

def count(by):
    return {c: Counter(g for recipe in rs for g in recipe) for c, rs in by.items()}

def shares(by):
    used = count(by)
    return {c: [used[c][g] / len(by[c]) for g in ingredients] for c in by}

def centre(share):
    mean = [sum(column) / len(share) for column in zip(*share.values())]
    return mean, {c: [s - m for s, m in zip(v, mean)] for c, v in share.items()}

def similarity(vectors):
    norm = {c: math.sqrt(sum(x * x for x in v)) for c, v in vectors.items()}
    return {a: {b: sum(x * y for x, y in zip(vectors[a], vectors[b])) / norm[a] / norm[b] for b in vectors} for a in vectors}

def cluster(sim):
    """Average-linkage tree. A node is (member cuisines, children); a leaf has no children."""
    groups = [((c,), ()) for c in sim]
    def linkage(a, b):
        return sum(sim[x][y] for x in a[0] for y in b[0]) / (len(a[0]) * len(b[0]))
    while len(groups) > 1:
        a, b = max(((a, b) for i, a in enumerate(groups) for b in groups[i + 1:]), key=lambda p: linkage(*p))
        groups = [g for g in groups if g is not a and g is not b] + [(a[0] + b[0], (a, b))]
    return groups[0]

def clades(node):
    return {frozenset(node[0])}.union(*map(clades, node[1])) if node[1] else set()

def stability(root, by):
    """How often each fork comes back when every cuisine's recipes are resampled with replacement."""
    rng, hits, real = random.Random(0), Counter(), clades(root)
    for _ in range(RESAMPLES):
        sample = {c: rng.choices(rs, k=len(rs)) for c, rs in by.items()}
        hits.update(real & clades(cluster(similarity(centre(shares(sample))[1]))))
    return {k: 100 * hits[k] / RESAMPLES for k in real}

def analyse(keys):
    """The page's tree and per-cuisine facts for one set of recipes. Tree leaves carry cuisine ids."""
    by = {}
    for k in sorted(keys, key=lambda k: (cuisine_of[k], k)):
        by.setdefault(cuisine_of[k], []).append(recipes[k])
    used, share = count(by), shares(by)
    mean, centred = centre(share)
    sim = similarity(centred)
    root = cluster(sim)
    stable = stability(root, by)

    def children(node):
        """Forks that rarely come back are merged into the fork above."""
        out = []
        for k in node[1]:
            out += children(k) if k[1] and stable[frozenset(k[0])] < STABLE else [k]
        return out

    order = []
    def branch(node, others):
        """A tree node, labelled with what it uses more than its sibling branches."""
        label = ""
        if others:
            avg = lambda members, i: sum(share[c][i] for c in members) / len(members)
            best = sorted((i for i, g in enumerate(ingredients) if g not in PANTRY),
                          key=lambda i: avg(others, i) - avg(node[0], i))[:3]
            label = ", ".join(WORDS.get(ingredients[i], ingredients[i]) for i in best)
        if not node[1]:
            order.append(node[0][0])
            return {"label": label, "cuisine": node[0][0]}
        kids = children(node)
        out = {"label": label, "kids": [branch(k, [c for o in kids if o is not k for c in o[0]]) for k in kids]}
        if others:
            out["held"] = round(stable[frozenset(node[0])])   # how many of the RESAMPLES brought this fork back
        return out

    tree = branch(root, [])
    info = {}
    for c in order:
        distinct = sorted((i for i in range(len(ingredients)) if share[c][i] >= 0.05), key=lambda i: -centred[c][i])[:6]
        info[c] = {
            "id": c,
            "name": NAMES.get(c, c.replace("_", " ").title()),
            "n": len(by[c]),
            "distinct": [[ingredients[i], round(share[c][i], 3), round(mean[i], 3)] for i in distinct],
            "near": sorted((o for o in by if o != c), key=lambda o: -sim[c][o])[:3],
            "total": sum(used[c].values()),
        }
    return tree, info, used

others = [k for k in recipes if cuisine_of[k] not in ADDED]
turkish = [k for k in recipes if k in dish]
tree, info, used = analyse(others)
order = list(info)
ids = sorted(order)

def rank(picks, used, totals):
    """Naive Bayes with every cuisine equally likely beforehand. app.js does the same sum."""
    V = len(ingredients)
    return sorted(ids, key=lambda c: -sum(math.log((used[c][p] + ALPHA) / (totals[c] + ALPHA * V)) for p in picks))

def evaluate():
    """Balanced top-1 and top-3 accuracy on a fifth of each cuisine's recipes, unseen by the counts."""
    rng, train, test = random.Random(0), {}, []
    for c in ids:
        keys = sorted(k for k in others if cuisine_of[k] == c)
        rng.shuffle(keys)
        cut = len(keys) // 5
        test += keys[:cut]
        train[c] = [recipes[k] for k in keys[cut:]]
    seen = count(train)
    totals = {c: sum(seen[c].values()) for c in ids}
    hit = {c: [0, 0, 0] for c in ids}
    for k in test:
        guess, c = rank(recipes[k], seen, totals), cuisine_of[k]
        hit[c][0] += guess[0] == c
        hit[c][1] += c in guess[:3]
        hit[c][2] += 1
    return {f"top{n}": sum(h[i] / h[2] for h in hit.values()) / len(ids) for i, n in enumerate((1, 3))}

def numbered(node):
    """Swap cuisine ids for their place in the page's list; a view's added cuisine comes after the others."""
    if "cuisine" in node:
        return {**node, "cuisine": order.index(node["cuisine"]) if node["cuisine"] in order else len(order)}
    return {**node, "kids": [numbered(k) for k in node["kids"]]}

def show(node, depth=0):
    print("  " * depth + f'{NAMES.get(node["cuisine"], node["cuisine"]) if "cuisine" in node else "*"}  [{node["label"]}]')
    for k in node.get("kids", []):
        show(k, depth + 1)

# The same tree again with one cuisine added. Turkish: all its recipes, only its main dishes, only its desserts, Food.com's.
# Then other Food.com labels.
views = []
for keys in (turkish, [k for k in turkish if dish[k] == "ana yemek"], [k for k in turkish if dish[k] == "tatlı"],
             foodcom["Turkish"], foodcom["Spanish"], foodcom["Iraqi"], foodcom["Pakistani"], foodcom["Russian"]):
    added = cuisine_of[keys[0]]
    v_tree, v_info, v_used = analyse(others + keys)
    views.append({"tree": numbered(v_tree), "cuisine": v_info[added], "counts": [v_used[added][g] for g in ingredients]})
    print(f"\n== with {added}, {len(keys)} recipes, near {v_info[added]['near']}, {len(v_tree['kids'])} top branches")
    show(v_tree)

data = {
    "alpha": ALPHA,
    "tree": numbered(tree),
    "cuisines": [info[c] for c in order],
    # ingredient name, then how many recipes of each cuisine (in the order above) use it
    "ingredients": [[g, *[used[c][g] for c in order]] for g in ingredients],
    "views": views,
    "score": {k: round(v, 3) for k, v in evaluate().items()},
}
(ROOT / "data.js").write_text("// Built by tools/build.py. Derived from CulinaryDB (CC BY-NC-SA 3.0) a Turkish recipe collection and Food.com totals (see README).\nwindow.DATA = "
                              + json.dumps(data, separators=(",", ":"), ensure_ascii=False) + ";\n", encoding="utf-8")
print("score:", data["score"])
