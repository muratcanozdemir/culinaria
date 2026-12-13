const D = window.DATA;
const $ = id => document.getElementById(id);
const el = (tag, props = {}, ...kids) => { const e = Object.assign(document.createElement(tag), props); e.append(...kids); return e; };
const pct = v => v < 0.005 ? "<1%" : Math.round(v * 100) + "%";
const byName = new Map(D.ingredients.map(row => [row[0], row.slice(1)]));
const rowOf = new Map(D.ingredients.map((row, i) => [row[0], i]));
const TURKISH = D.cuisines.length;
let view = 0; // 0: without Turkish, 1: with it, 2: main dishes only, 3: desserts only, 4: Food.com's Turkish
const cuisines = () => view ? [...D.cuisines, D.turkish[view - 1].cuisine] : D.cuisines;
const uses = (p, i) => i === TURKISH ? D.turkish[view - 1].counts[rowOf.get(p)] : byName.get(p)[i];
const picks = [];
const narrow = matchMedia("(max-width: 60rem)");
const opened = new Set();
let chosen = D.cuisines.findIndex(c => c.id === "italian");

/* Try it: naive Bayes with every cuisine equally likely beforehand (same sum as tools/build.py). */
function probabilities() {
  const V = D.ingredients.length;
  const logs = cuisines().map((c, i) => picks.reduce((s, p) => s + Math.log((uses(p, i) + D.alpha) / (c.total + D.alpha * V)), 0));
  const top = Math.max(...logs);
  const exp = logs.map(l => Math.exp(l - top));
  const sum = exp.reduce((a, b) => a + b, 0);
  return exp.map(x => x / sum);
}

function showPicks() {
  $("picks").replaceChildren(...picks.map(p => el("li", {}, el("button", {
    className: "btn", type: "button", textContent: p + " ×", ariaLabel: "Remove " + p,
    onclick: () => { picks.splice(picks.indexOf(p), 1); showPicks(); }
  }))));
  drawTree();
  if (!picks.length) { $("ranking").replaceChildren(); return; }
  const ranked = probabilities().map((p, i) => [p, i]).sort((a, b) => b[0] - a[0]).slice(0, 5);
  $("ranking").replaceChildren(...ranked.map(([p, i]) => {
    const bar = el("span");
    bar.style.transform = `scaleX(${p})`;
    return el("li", {},
      el("button", { className: "btn", type: "button", textContent: cuisines()[i].name, onclick: () => show(i) }),
      el("div", { className: "track" }, bar), el("output", { textContent: pct(p) }));
  }));
}

/* The family tree: nested lists, drawn sideways on wide screens and as an outline on narrow ones. */
const leaves = node => node.kids ? node.kids.flatMap(leaves) : [node.cuisine];

function drawTree() {
  const odds = picks.length ? probabilities() : null;
  const focus = document.activeElement?.dataset?.key;
  const item = (node, key) => {
    const p = odds ? leaves(node).reduce((s, i) => s + odds[i], 0) : 0;
    const chance = p >= 0.1 ? el("b", { textContent: " " + pct(p) }) : "";
    const li = el("li", { className: (node.kids ? "fork" : "leaf") + (p >= 0.2 ? " lit" : "") + (node.cuisine === TURKISH ? " new" : "") });
    if (!node.kids) {
      li.append(el("span", { className: "limb" }, el("span", { textContent: node.label })),
        el("button", { className: "name", type: "button", ariaPressed: String(node.cuisine === chosen), onclick: () => show(node.cuisine) },
          cuisines()[node.cuisine].name, chance));
      li.lastChild.dataset.key = key;
      return li;
    }
    const open = !narrow.matches || opened.has(key);
    const limb = narrow.matches
      ? el("button", { className: "limb", type: "button", ariaExpanded: String(open), onclick: () => { opened.has(key) ? opened.delete(key) : opened.add(key); drawTree(); } }, el("span", {}, node.label, chance))
      : el("span", { className: "limb" }, el("span", {}, node.label, chance));
    limb.dataset.key = key;
    li.append(limb);
    if (open) li.append(el("ul", {}, ...node.kids.map((k, j) => item(k, key + "." + j))));
    return li;
  };
  $("branches").replaceChildren(...currentTree().kids.map((k, j) => item(k, String(j))));
  if (focus) document.querySelector(`[data-key="${focus}"]`)?.focus({ preventScroll: true });
}

function show(i) { choose(i); $("cuisine").scrollIntoView(); }

const currentTree = () => view ? D.turkish[view - 1].tree : D.tree;

/* The list positions leading down to one cuisine, so a phone can open the way to it. */
function pathTo(node, cuisine, key) {
  if (!node.kids) return node.cuisine === cuisine ? [] : null;
  for (const [j, kid] of node.kids.entries()) {
    const found = pathTo(kid, cuisine, key === "" ? String(j) : key + "." + j);
    if (found) return key === "" ? found : [key, ...found];
  }
  return null;
}

const VERDICTS = [
  "Three tidy families. Greek sits by Italian, African by Middle Eastern. So where would you put Turkish?",
  "Not with Greek, not with the Middle East. Turkish lands on its own beside butter, flour and egg, and the other two families merge into one.",
  "Count only its main dishes and Turkish crosses over to olive oil, with Greek, Italian and Middle Eastern. Its sweets, soups, salads and breakfasts had pulled it to Europe. The other cuisines still count every recipe.",
  "Desserts alone go straight back to butter, flour and egg, closest to Scandinavian, British and Central European cooking. That was the pull. The other cuisines still count every recipe.",
  "Now take the recipes Food.com’s users labelled Turkish instead. They pair off with Middle Eastern cooking, and the tidy answer is back. Same cuisine name, different recipes: who chose and labelled them moved it."
];

function setView(next) {
  view = next;
  if (!view && chosen === TURKISH) chosen = D.cuisines.findIndex(c => c.id === "italian");
  opened.clear();
  if (view) pathTo(currentTree(), TURKISH, "").forEach(key => opened.add(key));
  $("verdict").textContent = VERDICTS[view];
  $("odds").textContent = `Odds assume all ${cuisines().length} cuisines are equally likely.`;
  document.querySelectorAll("[data-view]").forEach(b => b.ariaPressed = String(Number(b.dataset.view) === view));
  choose(view ? TURKISH : chosen);
  showPicks();
}

function add(text) {
  const name = text.trim().toLowerCase();
  if (!name) return;
  if (!byName.has(name)) {
    const close = [...byName.keys()].filter(k => k.includes(name)).slice(0, 4);
    $("msg").textContent = close.length ? "Did you mean: " + close.join(", ") + "?" : `“${name}” is not in the recipes.`;
    return;
  }
  $("msg").textContent = "";
  $("add").value = "";
  if (!picks.includes(name)) picks.push(name);
  showPicks();
}

/* One cuisine */
function choose(i) {
  chosen = i;
  const c = cuisines()[i];
  $("name").textContent = c.name + " cooking";
  $("sub").textContent = `The ingredients that set it apart, from ${c.n.toLocaleString("en")} recipes. The thick bar is this cuisine, the thin one the average cuisine.`;
  const track = (v, cls) => { const bar = el("span"); bar.style.transform = `scaleX(${v})`; return el("div", { className: cls }, bar); };
  $("distinct").replaceChildren(
    el("thead", {}, el("tr", {}, ...["Ingredient", "Here", "Average", "Share of recipes"].map(t => el("th", { scope: "col", textContent: t })))),
    el("tbody", {}, ...c.distinct.map(([g, here, avg]) => el("tr", {},
      el("th", { scope: "row", textContent: g }), el("td", { textContent: pct(here) }), el("td", { textContent: pct(avg) }),
      el("td", {}, track(here, "track"), track(avg, "track avg"))))));
  $("near").replaceChildren("Closest to: ", ...c.near.flatMap((id, k) => {
    const j = cuisines().findIndex(o => o.id === id);
    return [k ? ", " : "", el("a", { href: "#cuisine", textContent: cuisines()[j].name, onclick: () => choose(j) })];
  }));
  drawTree();
}

$("all").replaceChildren(...[...byName.keys()].map(value => el("option", { value })));
$("addBtn").onclick = () => add($("add").value);
$("add").onkeydown = e => { if (e.key === "Enter") add(e.target.value); };
$("add").oninput = e => { if (e.inputType === "insertReplacementText" || !e.inputType) add(e.target.value); };
$("examples").replaceChildren("Try: ", ...[["soy sauce", "ginger"], ["olive", "basil"], ["lime", "cilantro"]].map(set => el("button", {
  className: "btn", type: "button", textContent: set.join(" and "),
  onclick: () => { picks.splice(0, picks.length, ...set); $("msg").textContent = ""; showPicks(); }
})));
$("score").textContent = `The ingredient guesser was tested on recipes it had not seen. Averaged over the cuisines, its first guess was right ${pct(D.score.top1)} of the time and its top three ${pct(D.score.top3)}. A blind guess: ${pct(1 / D.cuisines.length)}.`;
narrow.onchange = drawTree;
document.querySelectorAll("[data-view]").forEach(b => b.onclick = () => setView(Number(b.dataset.view)));
picks.push("soy sauce", "ginger");
setView(0);
