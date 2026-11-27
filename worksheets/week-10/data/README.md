# Week 10 teaching data

## Wikipedia articles

`w10_articles.csv.gz` contains 413 distinct articles from the current Week 9
corpus of 439. A page enters if the reviewed venue–page crosswalk gives it at
least one own-site match. The 26 related-only articles are excluded. The page
with both own and related links enters through its own links.

Each article has one row and one `doc_id`. The pipe-separated `category` field
records distinct categories from own-site links. It combines the two music venue
labels into Music venue and shortens Museums and public galleries to Museum.
There are 156 Museum, 114 Music venue and 161 Theatre article memberships. An
article can enter more than one category comparison, but enters the model once.
Category means weight each article in that category equally.

The text is from the Week 9 corpus, with section-heading lines removed.
Wikipedia contributors, CC BY-SA 4.0. The URL, revision ID and revision
timestamp in each row identify the source. Use
`https://en.wikipedia.org/w/index.php?oldid=<revid>` to read that revision.

From the repository root, run `python scripts/prepare_week10_articles.py` to
rebuild the file from the current Week 9 corpus, the reviewed matches and the
article metadata in `data/wikipedia/`.

## Geographical data

- `data/london_cultural_venues_2023.csv` is the Greater London Authority venue
  inventory, 2023 release with spring/summer 2022 capture. We compare Libraries,
  Theatre, grassroots Music venues and Commercial galleries. Each dot represents
  a record, and records can share a location.

The scatter plot and street map use the supplied longitude and latitude
(WGS 84, EPSG:4326). The concentration maps use the supplied British National
Grid eastings and northings (EPSG:27700) to count records in equal-size squares.
The colour shows the percentage of each category's records in a square.
