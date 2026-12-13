#!/usr/bin/env python3
"""Build data.js from data/edgelist.csv. Standard library only:  python3 -I tools/build.py"""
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
         "central_european": "Central European", "east_european": "Eastern European", "south_american": "South American"}
ALPHA = 0.1

recipes, cuisine_of, type_of = defaultdict(set), {}, {}
with open(ROOT / "data" / "edgelist.csv", newline="", encoding="utf-8") as f:
    for row in csv.DictReader(f, delimiter=";"):
        if row["cuisine"] in SKIP:
            continue
        recipes[row["id"]].add(row["ingredient"])
        cuisine_of[row["id"]] = row["cuisine"]
        type_of[row["ingredient"]] = row["category"]

ids = sorted(set(cuisine_of.values()))
ingredients = sorted(type_of)
index = {name: i for i, name in enumerate(ingredients)}

def count(keys):
    n, used = Counter(), {c: Counter() for c in ids}
    for k in keys:
        n[cuisine_of[k]] += 1
        used[cuisine_of[k]].update(recipes[k])
    return n, used

def rank(picks, used, totals):
    """Naive Bayes with every cuisine equally likely beforehand. app.js does the same sum."""
    V = len(ingredients)
    return sorted(ids, key=lambda c: -sum(math.log((used[c][p] + ALPHA) / (totals[c] + ALPHA * V)) for p in picks))

def evaluate():
    """Balanced top-1 and top-3 accuracy on a fifth of each cuisine's recipes, unseen by the counts."""
    rng, train, test = random.Random(0), [], []
    for c in ids:
        keys = sorted(k for k in recipes if cuisine_of[k] == c)
        rng.shuffle(keys)
        cut = len(keys) // 5
        test += keys[:cut]
        train += keys[cut:]
    _, used = count(train)
    totals = {c: sum(used[c].values()) for c in ids}
    hit = {c: [0, 0, 0] for c in ids}
    for k in test:
        order, c = rank(recipes[k], used, totals), cuisine_of[k]
        hit[c][0] += order[0] == c
        hit[c][1] += c in order[:3]
        hit[c][2] += 1
    return {f"top{n}": sum(h[i] / h[2] for h in hit.values()) / len(ids) for i, n in enumerate((1, 3))}

n, used = count(recipes)
share = {c: [used[c][g] / n[c] for g in ingredients] for c in ids}
mean = [sum(share[c][i] for c in ids) / len(ids) for i in range(len(ingredients))]
centred = {c: [s - m for s, m in zip(share[c], mean)] for c in ids}

def similarity(vectors):
    norm = {c: math.sqrt(sum(x * x for x in v)) for c, v in vectors.items()}
    return {a: {b: sum(x * y for x, y in zip(vectors[a], vectors[b])) / norm[a] / norm[b] for b in ids} for a in ids}

def cluster(sim):
    """Average-linkage tree. A node is (member cuisines, children); a leaf has no children."""
    groups = [((c,), ()) for c in ids]
    def linkage(a, b):
        return sum(sim[x][y] for x in a[0] for y in b[0]) / (len(a[0]) * len(b[0]))
    while len(groups) > 1:
        a, b = max(((a, b) for i, a in enumerate(groups) for b in groups[i + 1:]), key=lambda p: linkage(*p))
        groups = [g for g in groups if g is not a and g is not b] + [(a[0] + b[0], (a, b))]
    return groups[0]

def clades(node):
    return {frozenset(node[0])}.union(*map(clades, node[1])) if node[1] else set()

def stability(root):
    """How often each fork comes back when every cuisine's recipes are resampled with replacement."""
    rng, hits, real = random.Random(0), Counter(), clades(root)
    by = {c: sorted(k for k in recipes if cuisine_of[k] == c) for c in ids}
    for _ in range(RESAMPLES):
        _, u = count(k for c in ids for k in rng.choices(by[c], k=len(by[c])))
        vec = {c: [u[c][g] / len(by[c]) for g in ingredients] for c in ids}
        avg = [sum(vec[c][i] for c in ids) / len(ids) for i in range(len(ingredients))]
        hits.update(real & clades(cluster(similarity({c: [s - m for s, m in zip(vec[c], avg)] for c in ids}))))
    return {k: 100 * hits[k] / RESAMPLES for k in real}

sim = similarity(centred)
root = cluster(sim)
stable = stability(root)

def children(node):
    """Forks that rarely come back are merged into the fork above."""
    out = []
    for k in node[1]:
        out += children(k) if k[1] and stable[frozenset(k[0])] < STABLE else [k]
    return out

order = []
def branch(node, others):
    """A tree node for the page, labelled with what it uses more than its sibling branches."""
    label = ""
    if others:
        avg = lambda members, i: sum(share[c][i] for c in members) / len(members)
        best = sorted((i for i, g in enumerate(ingredients) if g not in PANTRY),
                      key=lambda i: avg(others, i) - avg(node[0], i))[:3]
        label = ", ".join(WORDS.get(ingredients[i], ingredients[i]) for i in best)
    if not node[1]:
        order.append(node[0][0])
        return {"label": label, "cuisine": len(order) - 1}
    kids = children(node)
    return {"label": label, "kids": [branch(k, [c for o in kids if o is not k for c in o[0]]) for k in kids]}

tree = branch(root, [])

cuisines = []
for c in order:
    distinct = sorted((i for i in range(len(ingredients)) if share[c][i] >= 0.05), key=lambda i: -centred[c][i])[:6]
    cuisines.append({
        "id": c,
        "name": NAMES.get(c, c.replace("_", " ").title()),
        "n": n[c],
        "distinct": [[ingredients[i], round(share[c][i], 3), round(mean[i], 3)] for i in distinct],
        "near": sorted((o for o in ids if o != c), key=lambda o: -sim[c][o])[:3],
        "total": sum(used[c].values()),
    })

data = {
    "alpha": ALPHA,
    "recipes": len(recipes),
    "tree": tree,
    "cuisines": cuisines,
    # ingredient name, then how many recipes of each cuisine (in the order above) use it
    "ingredients": [[g, *[used[c][g] for c in order]] for g in ingredients],
    "score": {k: round(v, 3) for k, v in evaluate().items()},
}
(ROOT / "data.js").write_text("// Built by tools/build.py. Derived from CulinaryDB, CC BY-NC-SA 3.0.\nwindow.DATA = "
                              + json.dumps(data, separators=(",", ":")) + ";\n", encoding="utf-8")
print(len(recipes), "recipes,", len(ids), "cuisines,", len(ingredients), "ingredients")
print("score:", data["score"], "chance:", round(1 / len(ids), 3))
for c in cuisines:
    print(f'{c["name"]:18s} {c["n"]:6d}  {", ".join(d[0] for d in c["distinct"][:4]):50s} near {", ".join(c["near"])}')
