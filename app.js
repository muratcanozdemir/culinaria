const D = window.DATA;
const $ = id => document.getElementById(id);
const el = (tag, props = {}, ...kids) => { const e = Object.assign(document.createElement(tag), props); e.append(...kids); return e; };
const pct = v => v < 0.005 ? "<1%" : Math.round(v * 100) + "%";
const byName = new Map(D.ingredients.map(row => [row[0], row.slice(1)]));
const rowOf = new Map(D.ingredients.map((row, i) => [row[0], i]));
const ADDED = D.cuisines.length;
// 0: nothing added. Then Turkish: all, main dishes, desserts, Food.com's. Then a second Spanish, Iraqi, Pakistani, Russian.
let view = 0;
let newcomer = 1;   // the one picked in the menu, shown or not
const cuisines = () => view ? [...D.cuisines, D.views[view - 1].cuisine] : D.cuisines;
const uses = (p, i) => i === ADDED ? D.views[view - 1].counts[rowOf.get(p)] : byName.get(p)[i];
const picks = [];
let touched = false;   // the tree lights up only for ingredients the visitor chose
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
    onclick: () => { touched = true; picks.splice(picks.indexOf(p), 1); showPicks(); }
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

/* The family tree: nested lists, drawn sideways on wide screens and top to bottom on narrow ones. */
const leaves = node => node.kids ? node.kids.flatMap(leaves) : [node.cuisine];

/* The added cuisine's branch goes first, so choosing a view shows where it landed without scrolling. */
function addedFirst(node) {
  node.kids?.forEach(addedFirst);
  node.kids?.sort((a, b) => leaves(b).includes(ADDED) - leaves(a).includes(ADDED));
}
D.views.forEach(v => addedFirst(v.tree));

/* What a view did to the three families of the tree without any newcomer. A family's home is the top branch
   holding more than half of it. With no home it has broken up; families sharing one have merged. */
const families = D.tree.kids.map(k => ({ name: k.label.split(", ")[0], members: leaves(k) }));
function compare(tree) {
  const branches = tree.kids.map(leaves);
  const tags = new Map(), broken = [];
  const homes = families.map(f => {
    const home = branches.findIndex(b => f.members.filter(i => b.includes(i)).length > f.members.length / 2);
    if (home < 0) broken.push(f.name);
    f.members.filter(i => !branches[home]?.includes(i)).forEach(i => tags.set(i, `${home < 0 ? "was in" : "left"} the ${f.name} family`));
    return home;
  });
  const merged = branches.map((_, b) => families.filter((f, j) => homes[j] === b).map(f => f.name)).filter(names => names.length > 1);
  return { tags, broken, merged };
}

const list = names => names.length > 1 ? names.slice(0, -1).join(", ") + " and " + names.at(-1) : names[0];

/* What moved: each top branch of the new tree, by the families its cuisines came from. A family that mostly
   stayed together is counted; the cuisines that went elsewhere are named. */
function movedRows(tree) {
  return tree.kids.map(branch => {
    const here = leaves(branch);
    const from = families.flatMap(f => {
      const got = f.members.filter(i => here.includes(i));
      if (!got.length) return [];
      if (got.length === f.members.length) return [el("li", { textContent: `The ${f.name} family, all ${got.length}` })];
      if (got.length > f.members.length / 2) return [el("li", { textContent: `${got.length} of the ${f.members.length} in the ${f.name} family` })];
      return [el("li", { className: "gone", textContent: `${list(got.map(i => cuisines()[i].name))}, from the ${f.name} family` })];
    });
    if (here.includes(ADDED)) from.push(el("li", {}, el("mark", { textContent: cuisines()[ADDED].name + ", new" })));
    return el("li", {}, el("b", { textContent: branch.kids ? branch.label : cuisines()[branch.cuisine].name }), el("ul", {}, ...from));
  });
}

function showChanges() {
  if (!view) { $("changes").replaceChildren(); return; }
  const tree = currentTree(), { broken, merged } = compare(tree);
  const out = [`${tree.kids.length} top branches, against ${D.tree.kids.length} before.`,
    ...merged.map(names => `The ${list(names)} families merged.`), ...broken.map(name => `The ${name} family broke up.`)];
  $("changes").replaceChildren(el("p", { textContent: out.join(" ") }), el("ul", { className: "moved" }, ...movedRows(tree)));
}

function drawTree() {
  const odds = touched && picks.length ? probabilities() : null;
  const tags = view ? compare(currentTree()).tags : new Map();
  const focus = document.activeElement?.dataset?.key;
  const item = (node, key) => {
    const p = odds ? leaves(node).reduce((s, i) => s + odds[i], 0) : 0;
    const chance = p >= 0.1 ? el("b", { textContent: " " + pct(p) }) : "";
    const li = el("li", { className: (node.kids ? "fork" : "leaf") + (p >= 0.2 ? " lit" : "") + (node.cuisine === ADDED ? " new" : "") });
    if (!node.kids) {
      li.append(el("span", { className: "limb" }, el("span", { textContent: node.label })),
        el("button", { className: "name", type: "button", ariaPressed: String(node.cuisine === chosen), onclick: () => show(node.cuisine) },
          cuisines()[node.cuisine].name, chance));
      if (tags.has(node.cuisine)) li.lastChild.append(el("small", { textContent: tags.get(node.cuisine) }));
      li.lastChild.dataset.key = key;
      return li;
    }
    const held = node.held ? el("small", { textContent: node.held + "/100", title: `Came back in ${node.held} of 100 random redraws of the recipes` }) : "";
    if (node.held < 90) li.classList.add("shaky");
    li.append(el("span", { className: "limb" }, el("span", {}, node.label, chance), held), el("ul", {}, ...node.kids.map((k, j) => item(k, key + "." + j))));
    return li;
  };
  $("branches").replaceChildren(...currentTree().kids.map((k, j) => item(k, String(j))));
  if (focus) document.querySelector(`[data-key="${focus}"]`)?.focus({ preventScroll: true });
}

function show(i) { choose(i); $("cuisine").scrollIntoView(); }

const currentTree = () => view ? D.views[view - 1].tree : D.tree;

const VERDICTS = [
  "Three tidy families. Greek sits by Italian, African by Middle Eastern. So where would you put Turkish?",
  "Not with Greek, not with the Middle East. Turkish lands on its own beside butter, flour and egg, and the other two families merge into one.",
  "Count only its main dishes and Turkish crosses over to olive oil, with Greek, Italian and Middle Eastern. Its sweets, soups, salads and breakfasts had pulled it to Europe. Even so the tree does not go back: it has five top branches, with Indian alone. The other cuisines still count every recipe.",
  "Desserts alone go straight back to butter, flour and egg, closest to Scandinavian, British and Central European cooking. That was the pull. The other cuisines still count every recipe.",
  "Now take the recipes Food.com’s users labelled Turkish instead. Turkish pairs off with Middle Eastern cooking, as you might expect. The tree still does not go back: it has five top branches, and Indian stands alone. Same cuisine name, different recipes.",
  "Add a second Spanish collection, from Food.com. It lands right beside the first, just where it should. The three families still break into eight branches.",
  "Add Iraqi, from only 108 recipes. It joins Middle Eastern and African cooking, and the three families hold. Not every newcomer breaks them.",
  "Add Pakistani, from 163 recipes. It pairs off with Indian, and the tree splits into seven top branches.",
  "Add Russian. It lands with Eastern European, as you might guess. Even so, the other two families merge into one."
];

function setView(next) {
  view = next;
  if (!view && chosen === ADDED) chosen = D.cuisines.findIndex(c => c.id === "italian");
  if (view) newcomer = view;
  $("newcomer").value = String(newcomer);
  const added = D.views[newcomer - 1].cuisine.name;
  $("verdict").textContent = view || newcomer === 1 ? VERDICTS[view] : `The tree without the newcomer: three families. Where would you put ${added}?`;
  $("odds").textContent = `Odds assume all ${cuisines().length} cuisines are equally likely.`;
  document.querySelectorAll("[data-side]").forEach(b => b.ariaPressed = String(Number(b.dataset.side) === Number(view > 0)));
  showChanges();
  choose(view ? ADDED : chosen);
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
  touched = true;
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
  onclick: () => { touched = true; picks.splice(0, picks.length, ...set); $("msg").textContent = ""; showPicks(); }
})));
$("score").textContent = `The ingredient guesser was tested on recipes it had not seen. Averaged over the cuisines, its first guess was right ${pct(D.score.top1)} of the time and its top three ${pct(D.score.top3)}. A blind guess: ${pct(1 / D.cuisines.length)}.`;
document.querySelectorAll("[data-side]").forEach(b => b.onclick = () => setView(Number(b.dataset.side) && newcomer));
$("newcomer").onchange = e => setView(Number(e.target.value));
$("reveal").onclick = () => setView(1);   // the link itself scrolls to the tree
picks.push("soy sauce", "ginger");
setView(0);
