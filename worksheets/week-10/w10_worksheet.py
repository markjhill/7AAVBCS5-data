# ---
# jupyter:
#   jupytext:
#     text_representation:
#       extension: .py
#       format_name: percent
#       format_version: '1.3'
#       jupytext_version: 1.19.5
#   kernelspec:
#     display_name: Python 3
#     language: python
#     name: python3
# ---

# %% [markdown]
# # Week 10 — Topics in London theatre reviews
#
# **When journalists and bloggers review the same play at the same venue in the same year, what do they write about in similar ways? Where do their reviews differ?**
#
# Run the two setup cells. Work through Parts 1–5 in order and keep your notes from the first fit before changing the stop list. The supplied CSV has one review per row. Keep its data folder with this notebook. In Colab the file locator tries the module data repository if the file is missing.

# %%
from importlib.metadata import PackageNotFoundError, version
import subprocess
import sys

from packaging.version import Version

try:
    gensim_ready = Version(version("gensim")) >= Version("4.4.0")
except PackageNotFoundError:
    gensim_ready = False

if not gensim_ready:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "gensim>=4.4.0"])

# %%
from pathlib import Path
from urllib.request import urlretrieve

DATA_PATHS = {"w10_theatre_reviews.csv": "worksheets/week-10/data/w10_theatre_reviews.csv"}
DATA_REPO = "https://raw.githubusercontent.com/markjhill/7AAVBCS5-data/main/"


def teaching_file(name):
    relative = Path(DATA_PATHS[name])
    for parent in (Path.cwd(), *Path.cwd().parents):
        for candidate in (
            parent / "weeks/week-10/data" / name,
            parent / "data" / name,
            parent / "data" / relative,
            parent / relative,
        ):
            if candidate.is_file():
                return candidate
    target = Path.cwd() / "data" / name
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(name + ".part")
    url = DATA_REPO + relative.as_posix()
    try:
        urlretrieve(url, temporary)
    except Exception as error:
        temporary.unlink(missing_ok=True)
        raise FileNotFoundError(
            f"Could not load '{name}'. It is not in a 'data' folder next to the "
            f"notebook, and the download from {url} failed ({error}). "
            f"Add the file beside the notebook, or check that it has been "
            f"published to the 7AAVBCS5-data repository."
        ) from error
    temporary.replace(target)
    return target


def frex_scores(probabilities, exclusivity_weight=0.5):
    # Rank words so one scores well only if it is BOTH frequent in a topic AND
    # exclusive to it. `probabilities` is a get_topics() table in a DataFrame.
    # frequency: within each topic (a row), rank the words by probability, 0 to 1.
    frequency_rank = probabilities.rank(axis=1, method="max", pct=True)
    # exclusivity: each word's share of this topic out of all topics (down a column)...
    exclusivity = probabilities.div(probabilities.sum(axis=0), axis="columns")
    # ...then rank those shares within each topic (a row), 0 to 1.
    exclusivity_rank = exclusivity.rank(axis=1, method="max", pct=True)
    # combine the two ranks (a weighted harmonic mean); higher = more distinctive.
    return 1 / ((1 - exclusivity_weight) / frequency_rank
                + exclusivity_weight / exclusivity_rank)


def model_exclusivity(model, topn=10):
    # One score per model: on average, how exclusive are each topic's top words?
    import pandas as pd
    probabilities = pd.DataFrame(model.get_topics())
    # each word's share of its topic across all topics (0 = evenly shared, 1 = unique)
    exclusivity = probabilities.div(probabilities.sum(axis=0), axis="columns")
    topic_means = []
    for topic_id, weights in probabilities.iterrows():
        top_words = weights.nlargest(topn).index          # this topic's strongest words
        topic_means.append(exclusivity.loc[topic_id, top_words].mean())
    mean_exclusivity = sum(topic_means) / len(topic_means)
    # rescale so an evenly shared word sits at 0 (chance is 1/k) and a unique word at 1
    equal_share = 1 / model.num_topics
    return (mean_exclusivity - equal_share) / (1 - equal_share)


# %% [markdown]
# ## Part 1. Read a matched pair
#
# The CSV contains **240 reviews** from 2017–19. For each play–venue–year combination, we have one journalism review and one digital-criticism review. The two rows share a `pair_id`. That gives us fairly comparable subjects, though a play, venue and year may include more than one run.
#
# Run the cells. In pair 17, both critics review *Bat Out of Hell*. Identify one detail they both discuss and one difference in the way they write about it. Change the pair number if you want to see another example.

# %%
import pandas as pd

reviews = pd.read_csv(teaching_file("w10_theatre_reviews.csv"))
print(reviews.shape)
print(reviews["category"].value_counts())
reviews[["pair_id", "title", "source", "venue", "year"]].head()

# %%
pair_to_read = 17
pair = reviews.loc[reviews["pair_id"].eq(pair_to_read)]

for review in pair.itertuples(index=False):
    print(review.title, "·", review.source, "·", review.venue, "·", review.year)
    print(review.text[:650])
    print()

# %% [markdown]
# **Your notes**

# %% [markdown]
# ## Part 2. Decide what the model sees
#
# Tokenise the reviews and count the words as we did in the lecture. Look at the most frequent terms. Pick one common word and use the keyword-in-context cell to see how critics use it. Would it help distinguish topics in this corpus?
#
# Use the supplied starting stop list for the first fit. It removes some ordinal fragments and common terms in theatre criticism. Name one useful distinction we could lose by removing one of those words.
#
# Build the dictionary and document–term matrix. Check the number of documents, terms and empty rows. In the small table, explain what one zero and one non-zero entry mean.

# %%
from collections import Counter
from gensim.parsing.preprocessing import remove_short_tokens, remove_stopword_tokens
from gensim.utils import tokenize

texts = []
raw_frequencies = Counter()
for text in reviews["text"]:
    words = list(tokenize(text, lowercase=True))
    words = remove_short_tokens(words, minsize=2)
    words = remove_stopword_tokens(words)
    texts.append(words)
    raw_frequencies.update(words)

pd.DataFrame(raw_frequencies.most_common(15), columns=["word", "count"])

# %%
import re

keyword = "production"
original_text = " ".join(reviews["text"])
snippets = re.findall(r".{0,40}\b" + re.escape(keyword) + r"\b.{0,40}",
                      original_text, flags=re.IGNORECASE)
for snippet in snippets[:8]:
    print(snippet)

# %%
extra_stopwords = {"th", "st", "nd", "play", "production", "theatre", "like", "stage"}

model_texts = []
for words in texts:
    kept = remove_stopword_tokens(words, stopwords=extra_stopwords)
    model_texts.append(kept)

# %%
from gensim.corpora import Dictionary
from gensim.matutils import corpus2dense

vocabulary = Dictionary(model_texts)
vocabulary.filter_extremes(no_below=5, no_above=0.8, keep_n=3500)

corpus = []
for words in model_texts:
    corpus.append(vocabulary.doc2bow(words))

dtm = pd.DataFrame(
    corpus2dense(corpus, num_terms=len(vocabulary)).T.astype(int),
    index=reviews["title"],
    columns=[vocabulary[i] for i in range(len(vocabulary))],
)
print(dtm.shape, "= documents and terms")
print("Documents with no retained terms:", corpus.count([]))
dtm.iloc[:4, :6]

# %% [markdown]
# **Your notes**

# %% [markdown]
# ## Part 3. Fit one model and find a topic to investigate
#
# Start with four topics. Keep the seed and number of passes fixed. Fit **one model on both review types**, then compare the two word lists for each topic.
#
# Use Topic 0 as a starting example. Write a provisional label from two or three words. Rank the reviews by Topic 0 share, then check at least two high-share reviews. Change the rank and look for the word you chose in the original prose. Does the wording support your label?

# %%
from gensim.models import LdaModel

k = 4
lda = LdaModel(corpus=corpus, id2word=vocabulary, num_topics=k,
               passes=10, random_state=42)

# %%
words = [lda.id2word[i] for i in range(len(lda.id2word))]
beta = pd.DataFrame(lda.get_topics(), columns=words)
frex = frex_scores(beta)

number_of_words = 6
word_table = {}
for topic_id in range(k):
    word_table[(f"Topic {topic_id}", "probable")] = beta.loc[topic_id].nlargest(number_of_words).index
    word_table[(f"Topic {topic_id}", "FREX")] = frex.loc[topic_id].nlargest(number_of_words).index
pd.DataFrame(word_table)

# %%
rows = []
for counts in corpus:
    mixture = lda.get_document_topics(counts, minimum_probability=0)
    rows.append(dict(mixture))

shares = pd.DataFrame(rows, dtype="float64").add_prefix("Topic ")
results = reviews.join(shares)

# %%
chosen_topic = "Topic 0"
ranked_reviews = results.sort_values(chosen_topic, ascending=False)
exemplars = ranked_reviews[["pair_id", "title", "source", "category"]].head(5).copy()
exemplars["Topic share (%)"] = ranked_reviews[chosen_topic].head(5).mul(100)
exemplars.round(1)

# %%
rank = 0
example = ranked_reviews.iloc[rank]
print(example["title"], "·", example["source"])
print(example["text"][:450])

keyword = "photo"
snippets = re.findall(r".{0,50}\b" + re.escape(keyword) + r"\b.{0,60}",
                      example["text"], flags=re.IGNORECASE)
for snippet in snippets[:4]:
    print(snippet)

# %% [markdown]
# **Your notes**

# %% [markdown]
# ## Part 4. Compare the topic across reviews
#
# Read across each row of the category table to see the average mixture. How large is the Topic 0 difference?
#
# Now inspect the matched pairs for the three highest-share reviews. The second table gives **shares from 0 to 1** for each review. Find a pair where both reviews have a high Topic 0 share and a pair where the reviews differ sharply. Read those pairs before deciding whether the caption wording explains the whole topic.
#
# Record a cautious claim about this sample before changing the model.

# %%
groups = results.groupby("category")
comparison = groups[shares.columns].mean().mul(100).round(1)
comparison.assign(Documents=groups.size())

# %%
pair_ids_to_check = [17, 41, 45]
results.loc[results["pair_id"].isin(pair_ids_to_check),
            ["pair_id", "title", "source"] + list(shares.columns)].round(3)

# %% [markdown]
# **Your notes**

# %% [markdown]
# ## Part 5. Change one thing and check your interpretation
#
# Add `"photo"` and `"credit"` to the stop list in Part 2. Run from that cell through Parts 3 and 4 again. Keep four topics, the same documents and the same fit settings.
#
# Compare the new word lists and high-share reviews with your notes. Match topics by their words and examples, since a topic number can refer to a different group after a refit. Removing two words may leave names and descriptions from their captions.
#
# **Write your finding.** Give one number, one detail from a review, and one limitation. Explain what changed after the refit and what that changes about your first claim.

# %% [markdown]
# **Your notes**

# %% [markdown]
# ## If you finish early
#
# Keep the revised vocabulary and try five topics. Is there a topic with a clearer subject or register that you can support from two reviews? Check the top words and the reviews before deciding. Run the diagnostics cell once for each fit if you want to compare its coherence and exclusivity.

# %%
from gensim.models import CoherenceModel

diagnostic = CoherenceModel(model=lda, texts=model_texts, dictionary=vocabulary,
                           coherence="c_v", topn=10, processes=1)
print("Coherence:", round(diagnostic.get_coherence(), 3))
print("Exclusivity:", round(model_exclusivity(lda), 3))

# %% [markdown]
# ## Source
#
# Mylène Maignant, Damien Pellé, Gaëtan Brison and Thierry Poibeau, [Drama Critiques’ Database](https://doi.org/10.5281/zenodo.6799656), 2022. CC BY 4.0. The CSV retains publication, reviewer, title and date where supplied. See the accompanying data notes for the selection rules.
