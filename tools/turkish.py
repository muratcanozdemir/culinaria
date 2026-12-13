#!/usr/bin/env python3
"""Make data/turkish.csv: the Turkish recipes' ingredients under the names CulinaryDB uses.

python3 -I tools/turkish.py     (downloads about 8 MB; only needed to redo the mapping)
"""
import csv, json, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ("https://huggingface.co/datasets/104bit/turkish-recipe-dataset/resolve/"
          "4d5520737993452e55e175a11b57fc4e158d3275/recipes_groq_cleaned.json")
# Turkish ingredient=CulinaryDB ingredient. The most frequent ones; the rest are left out.
MAP = """tuz=salt;un=flour;zeytinyağı=olive;yumurta=egg;yumurta sarısı=egg;yumurta akı=egg;yumurta beyazı=egg
karabiber=pepper;toz şeker=sugar;pudra şekeri=sugar;kesme şeker=sugar;şeker=sugar;süt=milk;ılık süt=milk
soğuk süt=milk;soğan=onion;kuru soğan=onion;orta boy soğan=onion;arpacık soğan=shallot;taze soğan=scallion
tereyağı=butter;tere yağı=butter;tereyağ=butter;tereayağı=butter;tereçağı=butter;sarımsak=garlic
sarimsak=garlic;sarıkmsak=garlic;sarımsak tozu=garlic;su=water;sıcak su=water;ılık su=water
soğuk su=water;maydanoz=parsley;yoğurt=yogurt;süzme yoğurt=yogurt;kabartma tozu=baking powder
karbonat=baking soda;sıvı yağ=vegetable oil;sıvıyağ=vegetable oil;margarin=margarine;vanilya=vanilla
domates salçası=tomato;dolusudomates salçası=tomato;domates=tomato;çeri domates=tomato;çeri domatesi=tomato
domates püresi=tomato;limon suyu=lemon;limon=lemon;limon kabuğu rendesi=lemon;limon kabuğu=lemon
kırmızı pul biber=chili pepper;pul biber=chili pepper;pulbiber=chili pepper;kırmızı pulbiber=chili pepper
kırmızı toz biber=paprika;biber salçası=capsicum;yeşil biber=capsicum;kırmızı biber=capsicum
kırmızı kapya biber=capsicum;kapya biber=capsicum;sivri biber=capsicum;çerliston biber=capsicum
közlenmiş kırmızı biber=capsicum;biber=capsicum;patates=potato;orta boy patates=potato;havuç=carrot
dereotu=dill;kekik=thyme;kimyon=cumin;kıyma=beef;köftelik kıyma=beef;kavrulmuş kıyma=beef;kuşbaşı doğranmış et=beef
kuşbaşı et=beef;et suyu=beef;tavuk göğsü=chicken;tavuk göğsü fileto=chicken;tavuk baget=chicken
tavuk suyu=chicken;nişasta=cornstarch;mısır nişastası=cornstarch;buğday nişastası=cornstarch
beyaz peynir=cheese;rendelenmiş beyaz peynir=cheese;kaşar peynir=cheese;kaşar peyniri=cheese
rendelenmiş kaşar peynir=cheese;rendelenmiş kaşar peyniri=cheese;lor peynir=cheese;lor peyniri=cheese
labne peyniri=cheese;kakao=cocoa;kuru nane=mint;nane=mint;taze nane=mint;ceviz=walnut;ceviz içi=walnut
kırık ceviz=walnut;dövülmüş ceviz=walnut;ceviz kırığı=walnut;susam=sesame;kavrulmuş susam=sesame
tahin=sesame;galeta unu=bread;ekmek=bread;tost ekmeği=bread;yufka=wheat;baklavalık yufka=wheat
erişte=pasta;makarna=pasta;arpa şehriye=pasta;tel şehriye=pasta;irmik=semolina;kabak=zucchini
patlıcan=eggplant;pirinç=rice;pilavlık pirinç=rice;bulgur=bulgur;ince bulgur=bulgur;pilavlık bulgur=bulgur
instant kuru maya=yeast;yaş maya=yeast;çörek otu=nigella seed;hindistan cevizi=coconut;konserve mısır=corn
konservemısır=corn;mısır unu=cornflour;sirke=vinegar;elma sirkesi=vinegar;salatalık=cucumber
bitter çikolata=chocolate;sütlü çikolata=chocolate;damla çikolata=chocolate;tarçın=cinnamon
karanfil=clove;sıvı krema=cream;süt kreması=cream;krema=cream;kültür mantarı=mushroom;mantar=mushroom
nar ekşisi=pomegranate;fındık=hazelnut;fındık kırığı=hazelnut;yeşil mercimek=lentil;kırmızı mercimek=lentil
haşlanmış nohut=chickpea;nohut=chickpea;ıspanak=spinach;köri=curry powder;karnabahar=cauliflower
muz=banana;pekmez=molass;yeşil toz fıstık=pistachio;semizotu=purslane;pırasa=leek;elma=apple
portakal suyu=orange;brokoli=broccoli;zerdeçal=turmeric;kereviz=celery;kereviz yaprağı=celery
çilek=strawberry;haşlanmış bezelye=pea;bezelye=pea;siyah zeytin=olive;yeşil zeytin=olive;fesleğen=basil
defne yaprağı=bay laurel;vişne=cherry;kırmızı pancar=beet;mavi haşhaş=poppy seed;nescafe=coffee
soya sosu=soy sauce;çam fıstığı=pine;kuş üzümü=currant;bal kabağı=pumpkin;süzme bal=honey;bal=honey
lahana=cabbage;çiğ badem=almond;file badem=almond"""

names = dict(p.split("=") for p in MAP.replace("\n", ";").split(";") if p)
with open(ROOT / "data" / "edgelist.csv", newline="", encoding="utf-8") as f:
    known = {r["ingredient"] for r in csv.DictReader(f, delimiter=";")}
assert not set(names.values()) - known, set(names.values()) - known

with urllib.request.urlopen(SOURCE) as response:
    recipes = json.load(response)
recipes = recipes if isinstance(recipes, list) else next(v for v in recipes.values() if isinstance(v, list))

kept = mapped = total = 0
with open(ROOT / "data" / "turkish.csv", "w", newline="", encoding="utf-8") as f:
    out = csv.writer(f, delimiter=";", lineterminator="\n")
    out.writerow(["id", "ingredient", "dish"])
    for i, recipe in enumerate(recipes):
        used = {(m.get("isim") or "").strip().lower() for m in recipe["malzemeler"] if isinstance(m, dict)} - {""}
        english = sorted({names[u] for u in used if u in names})
        total += len(used)
        mapped += sum(u in names for u in used)
        if len(english) >= 2:
            kept += 1
            out.writerows([f"tr{i}", g, recipe["kategori"]] for g in english)
print(kept, "recipes kept;", f"{mapped / total:.0%} of ingredient uses mapped")
