# Data notes

Where the product data comes from, and what Horayra needs to confirm. Collected in December 2026 from horayra.life and the [product catalogue](https://horayra.life/wp-content/uploads/2026/10/horayra-product-catalogue.pdf). The catalogue text is drawn as shapes, so its numbers were read by eye.

Each value in `backend/data/products.json` has a `status`, a `source_url` and, if it isn't official, a `note`:

- `official`: published by Horayra
- `unconfirmed`: published, but Horayra's sources disagree or the source is doubtful
- `demo`: a placeholder, not published anywhere

The app shows this label next to the value.

## Values in use

| Product | Page | Protein | Fat | Fiber | Ash | Calories (3,985 kcal/kg) |
|---|---|---|---|---|---|---|
| Adult | 3 | 28 | 11 | 4 | 6 | official |
| Kitten | 4 | 32 | **17** | 4 | 6 | unconfirmed |
| Hair & Skin | 5 | **28.5** | 16 | 4 | 6 | unconfirmed |
| Sterilized | 6 | 28 | 11 | 4 | 6 | unconfirmed |
| Mother & Kitten | 7 | **32** | **12** | 4 | 6 | unconfirmed |
| Urinary | 8 | 28 | 14 | 4 | 7 | demo |
| Sensitive Stomach | 9 | 29 | 15 | 4 | 8 | demo |
| Digestive | 10 | 29 | 16 | 6 | 8 | demo |

Percentages are from the catalogue. Bold means the bag says something else.

## Horayra should confirm

1. **Calories per kg for each food. This matters most, because every gram amount depends on it.** The bag backs all print 3,985 kcal/kg and 460 kcal per cup, although protein and fat differ between foods. A rough estimate from the Adult analysis (assuming 10% moisture) gives about 3,350 kcal/kg. If the true figure is lower than the label, the app's portions are too small.
2. **Care Line calories.** None were found. The app borrows the Adult figure and labels it as demo data.
3. **Kitten bag.** The front says 12% fat and "+1 years"; the catalogue says 17% and 2 to 12 months. The bag-back image is the Adult one.
4. **Hair & Skin protein.** Front of bag 33%, catalogue 28.5%.
5. **Mother & Kitten.** Front of bag 34% protein and 22% fat, catalogue 32% and 12%.
6. **Ingredient lists.** The website panels list wheat bran, the bag backs list hulless barley. No full list was found for the Care Line.
7. **Barcode.** The visible bags show the same one, 6281000015148.
8. **Adult bag back.** It says fiber and moisture are "Not less than", where other bags say "Not more than".
9. **Care Line sizes.** The website lists five, the catalogue only 1.5 kg.
10. **Feeding table.** No grams-per-day table was found. If Horayra has one, it should replace or check the app's calculation.

## Changing a value

Edit `backend/data/products.json`, set the status and source, run `scripts/ingest.py`, then run the tests. Guides marked `verbatim: true` in `backend/data/knowledge` are quoted word for word, so schedules stay exact.
