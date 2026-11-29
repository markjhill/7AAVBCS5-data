# London theatre reviews

`w10_theatre_reviews.csv.gz` contains 3,660 reviews. Each of the 1,830 pairs has
one journalism review and one review from a theatre blog or website of the same
play title at the same matched venue in the same year. A pair can include
different runs of a play. `pair_id` identifies the two rows. Each row is one review.

The sample covers 2010–20. It includes reviews with at least 100
whitespace-separated words and excludes exact duplicate review texts. One
review per source type was selected with a fixed seed for each eligible
play–venue–year group. The teaching file includes all eligible groups. The
review wording is unchanged. Title, venue, year, source, date and reviewer
travel with each row, where supplied.

The review types differ in publication mix and typical review length. The
pairs balance coverage of play titles, venues and years. They still reflect
which publications and reviews are available in the source.

Mylène Maignant, Damien Pellé, Gaëtan Brison and Thierry Poibeau,
[*Drama Critiques’ Database*](https://doi.org/10.5281/zenodo.6799656), 2022.
CC BY 4.0. The sample uses the course's venue-matched copy of that dataset.

To rebuild from the repository root, run
`python scripts/prepare_week10_workshop_data.py`.
