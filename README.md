# Culinaria

What sets 23 cuisines apart: a family tree split by ingredients, a closer look at each, and an ingredient picker.

- Live: https://muratcanozdemir.github.io/culinaria/ (a push to `main` deploys it).
- Local: open `index.html`. No build step.
- Rebuild the data: `python3 -I tools/build.py` (reads `data/edgelist.csv`, writes `data.js`).

## Data and licence

Recipes: [CulinaryDB](https://cosylab.iiitd.edu.in/culinarydb/) (CC BY-NC-SA 3.0), taken from the prepared copy in
[claudiocaprioli/ingredient-combination](https://github.com/claudiocaprioli/ingredient-combination).
`data/edgelist.csv` and `data.js` carry that licence: non-commercial, with attribution, share alike.

The code is [MIT](LICENSE). That licence does not cover the recipe data: `data/edgelist.csv` and `data.js` stay
under CC BY-NC-SA 3.0 as above.
