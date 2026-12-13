# Culinaria

What sets 23 cuisines apart: a family tree split by ingredients, and what happens to it when Turkish cuisine is added
(all its recipes, only its main dishes, only its desserts, or what Food.com's users label Turkish), or a second Spanish
collection, Iraqi, Pakistani or Russian. Plus a closer look at each cuisine and an ingredient picker.

- Live: https://muratcanozdemir.github.io/culinaria/ (a push to `main` deploys it).
- Local: open `index.html`. No build step.
- Rebuild the data: `python3 -I tools/build.py` (reads the CSV files in `data/`, writes `data.js`).
- Redo the Turkish ingredient mappings: `python3 -I tools/turkish.py` and `python3 -I tools/foodcom.py`.

## Data and licence

Recipes: [CulinaryDB](https://cosylab.iiitd.edu.in/culinarydb/) (CC BY-NC-SA 3.0), taken from the prepared copy in
[claudiocaprioli/ingredient-combination](https://github.com/claudiocaprioli/ingredient-combination).
`data/edgelist.csv` and `data.js` carry that licence: non-commercial, with attribution, share alike.

Turkish recipes: [104bit/turkish-recipe-dataset](https://huggingface.co/datasets/104bit/turkish-recipe-dataset) (MIT, as
labelled there). `data/turkish.csv` holds only the mapped ingredient names per recipe.

Food.com cuisine labels (Turkish, Spanish, Iraqi, Pakistani, Russian): [Karo8870/food.com-parsed-dataset](https://huggingface.co/datasets/Karo8870/food.com-parsed-dataset),
which states no licence. `data/foodcom_totals.csv` holds only how many recipes under each label use each ingredient, not the recipes.

The code is [MIT](LICENSE). That licence does not cover the recipe data: `data/edgelist.csv` and `data.js` stay
under CC BY-NC-SA 3.0 as above.
