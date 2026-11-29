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
# # Week 10 - topic modelling and GIS
#
# What themes recur in descriptions of London's cultural venues, and where are the recorded venues located?
#
# Run setup, then work through the numbered stops with the slides. Keep the teaching data beside the notebook or let the locator download it in Colab.
#
# To model another collection, set `data_source` in stop 01 to your CSV. Include one document per row with `title` and `text` columns. Add `category` for group comparisons if you have one. Start with an empty extra stop list and choose vocabulary thresholds that suit your collection.

# %%
from importlib.metadata import PackageNotFoundError, version
import subprocess
import sys

from packaging.version import Version

for package, minimum in (("gensim", "4.4.0"), ("wordcloud", "1.9.0"),
                         ("folium", "0.16.0")):
    try:
        installed = Version(version(package)) >= Version(minimum)
    except PackageNotFoundError:
        installed = False
    if not installed:
        subprocess.check_call(
            [sys.executable, "-m", "pip", "install", "-q", f"{package}>={minimum}"]
        )

# %%
from pathlib import Path
from urllib.request import urlretrieve

DATA_PATHS = {
    "w10_articles.csv.gz": "worksheets/week-10/data/w10_articles.csv.gz",
    "london_cultural_venues_2023.csv": "london_cultural_venues_2023.csv",
}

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


# ---------------------------------------------------------------------------
# Supplied helpers: FREX and exclusivity.
# gensim has no FREX or exclusivity measure of its own — both come from R's
# "stm" package — so we provide small versions here. You can reuse them
# unchanged on any gensim LDA model. Each one starts from model.get_topics(),
# gensim's table of topic-by-word probabilities: one row per topic, one column
# per dictionary word, each row summing to 1.
# ---------------------------------------------------------------------------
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
# ## Jump to a demonstration
#
# | Step | Demonstration |
# |---|---|
# | 01 | Load the articles |
# | 02 | Read one full article |
# | 03 | Prepare the tokens |
# | 04 | Count tokens before modelling |
# | 05 | Look up a word in context |
# | 06 | Add stop words for this corpus |
# | 07 | Make a word cloud from the same counts |
# | 08 | Build a vocabulary and count rows |
# | 09 | The document–term matrix |
# | 10 | Choose k and fit LDA |
# | 11 | Read probable and distinctive words |
# | 12 | Draw a cloud for each topic |
# | 13 | Look across all documents |
# | 14 | Find exemplars of one topic |
# | 15 | Check a label against the text |
# | 16 | Compare all topics across categories |
# | 17 | Fit and score models with three, four and five topics |
# | 18 | Plot coherence and exclusivity across k |
# | 19 | Compare topic words at k = 3, 4 and 5 |
# | 20 | Plot longitude and latitude |
# | 21 | Put the same dots on a street map |
# | 22 | Make a heatmap for each category |
# | 23 | Quantifying the spread |

# %% [markdown]
# # Part II: Build and check a topic model

# %% [markdown]
# ## 01. Load the articles
#
# Start with one document per row. We use a CSV with a `title` and a `text` column.

# %% source_label="live-01"
import pandas as pd

data_source = teaching_file("w10_articles.csv.gz")
# For your own data, replace the line above with: data_source = "my_articles.csv"
articles = pd.read_csv(data_source)
# drop rows with no text, then renumber the rows 0, 1, 2 … with no gaps, so that
# later we can reliably pick an article by its row number.
articles = articles.dropna(subset=["text"]).reset_index(drop=True)
articles[["title"]].head()

# %% [markdown]
# Name your columns `title` and `text`. Include `category` if you want to compare groups later.

# %% [markdown]
# ## 02. Read one full article
#
# Bankside Gallery is a short example. Read the full text that will enter the model.

# %% source_label="live-02"
article_row = 22                 # any row; change it to read a different article
article = articles.iloc[article_row]   # .iloc selects one row by its position
print(article["title"])
print()
print(article["text"])

# TRY: Change the row and look at some other options. 
# Get to understand what's in your corpus.

# %% [markdown]
# Change the row number to read another document. Which details tell you what this place is and what it does?

# %% [markdown]
# ## 03. Prepare the tokens
#
# Start with one article, then apply the same rules to the corpus.
#
# We lower-case, remove single-character tokens and apply Gensim's English stop list.

# %% source_label="live-03"
from gensim.parsing.preprocessing import remove_short_tokens, remove_stopword_tokens
from gensim.utils import tokenize

# tokenize() splits a string into lowercase words. We run it on our one article...
tokens = list(tokenize(article["text"]))

# ... then loop over every article to build `texts`: one cleaned token list per article.
texts = []
for text in articles["text"]:
    words = list(tokenize(text, lowercase=True))
    words = remove_short_tokens(words, minsize=2)      # drop 1-character tokens
    texts.append(remove_stopword_tokens(words))        # drop common English stop words

# Let's compare
print("Tokenised text:", tokens[:12])
print("Pre-processed text:", texts[article_row][:12])

# Note the differences between the two ouputs
# LOOK: what has disappeared from the raw article, and is anything useful gone with it?

# %% [markdown]
# ## 04. Count tokens before modelling
#
# Check what the preprocessing rules leave behind.

# %% source_label="live-04"
from collections import Counter
import matplotlib.pyplot as plt

# Counter is a dict that counts/tallies/adds up things; 
# .update(list) adds one article's words to the running totals,
# so after the loop it holds every word's corpus count.
raw_frequencies = Counter()
for words in texts:
    raw_frequencies.update(words)

# .most_common(15) returns the 15 highest-count (word, count) pairs.
top = pd.Series(dict(raw_frequencies.most_common(15)))
top.sort_values().plot.barh(figsize=(7, 3), xlabel="Token count")
plt.tight_layout()
plt.show()

# TRY: modifying the most common words number - are there some further
# down that you may want to look at?
# LOOK: which of the top tokens are real words, and which are fragments like 'th' or 'st'?

# %% [markdown]
# Look for fragments, names and common words that might dominate the model.

# %% [markdown]
# ## 05. Look up a word in context
#
# A topic word on its own can be ambiguous. Read it in its sentences to see what it is doing.

# %% source_label="live-11"
import re

# KWIC ("keyword in context") from TWO views of the same word:
#  - "tokens": the cleaned token stream from step 03, where fragments like "nd"
#    (from "2nd") or "st"/"th" appear — this shows what such a fragment refers to.
#  - "original": the raw article text, for readable, real-sentence context.
# Same search each time: .{0,40} is "up to 40 characters", \b marks a word boundary.
keyword = "nd"
token_text = " ".join(token for document in texts for token in document)
original_text = " ".join(articles["text"])

for view, text in [("tokens", token_text), ("original", original_text)]:
    snippets = re.findall(r".{0,40}\b" + re.escape(keyword) + r"\b.{0,40}", text, flags=re.IGNORECASE)
    print(f"----- {view}: {len(snippets)} hits -----")
    for snippet in snippets[:8]:
        print(snippet)

# LOOK: a fragment like "nd" shows up under "tokens" but not "original" — it's a
#       tokeniser artefact, the cue to add it to the stop list next.
# TRY:  set keyword to "th", "st", or a real word like "theatre".

# %% [markdown]
# Change `keyword` to inspect any word. A fragment like `nd`, `th` or `st` shows up in the **tokens** view but not the **original** — a sign it is a tokeniser artefact worth adding to the stop list next. A real word shows readable context in both views.

# %% [markdown]
# ## 06. Add stop words for this corpus
#
# Check why the fragments appear. Then try a corpus-specific stop list and count again.

# %% source_label="live-05"
print(list(tokenize("1st, 4th, St Paul's", lowercase=True)))

# a second, corpus-specific stop-word pass on top of the English list above.
extra_stopwords = {"th", "st"}
model_texts = []
frequencies = Counter()
for words in texts:
    kept = remove_stopword_tokens(words, stopwords=extra_stopwords)
    model_texts.append(kept)
    frequencies.update(kept)                           # tally the surviving words

# Below is just for illustration - it puts the two 
# counts side by side and keep just the "th"/"st" rows to compare.
pd.DataFrame({"before": pd.Series(raw_frequencies),
              "after": pd.Series(frequencies)}).reindex(
                  ["th", "st"]).fillna(0).astype(int)
# LOOK: did 'th' and 'st' drop to zero in the 'after' column?

# %% [markdown]
# Dropping `st` also drops the abbreviation for *Saint*. Try keeping it, or change the list for your own data.

# %% [markdown]
# ## 07. Make a word cloud from the same counts
#
# Use the updated frequencies to look at the vocabulary going into the next step.

# %% source_label="live-06"
from wordcloud import WordCloud

# WordCloud draws a word picture; generate_from_frequencies sizes each word by
# its count (the Counter from the previous cell); imshow then displays the image.
cloud = WordCloud(width=800, height=340, max_words=65,
                  background_color="white", random_state=42)
cloud.generate_from_frequencies(frequencies)
plt.figure(figsize=(8, 3))
plt.imshow(cloud)
plt.axis("off")
plt.show()

# try modifying the max_words or other parameters.
# LOOK: any word still looming large that you would reconsider before fixing the vocabulary?

# %% [markdown]
# Larger words tend to be more frequent. Use the counts for a numerical comparison.

# %% [markdown]
# ## 08. Build a vocabulary and count rows
#
# Choose how widespread a term should be before it enters the model.

# %% source_label="live-07"
from gensim.corpora import Dictionary

# The model needs a fixed vocabulary: the columns of the document-word table.
# Dictionary collects every word; filter_extremes then trims BOTH extremes,
# because very common and very rare words both blur the topics:
#   no_below=5    drop words in fewer than 5 articles  (too rare to form a pattern)
#   no_above=0.8  drop words in over 80% of articles   (too common to separate topics)
#   keep_n=3500   cap the vocabulary at the 3500 most frequent survivors
minimum_articles = 5
maximum_article_share = 0.8
vocabulary = Dictionary(model_texts)
vocabulary.filter_extremes(no_below=minimum_articles,
                           no_above=maximum_article_share, keep_n=3500)

# doc2bow lists each article as (word id, count) pairs — only the words it uses,
# since the absent ones are just zero — and these counts are what the model reads.
corpus = []
for words in model_texts:
    corpus.append(vocabulary.doc2bow(words))

print(len(corpus), "documents and", len(vocabulary), "terms")
# Empty rows are articles left with no vocabulary words; they get meaningless
# topics, so we check this is 0 before fitting (loosen the thresholds if not).
print("Documents with no retained terms:", corpus.count([]))

# LOOK: how many terms survived, and is any document left with none?
# TRY:  raise no_below or lower no_above (for a small corpus go the other way,
#       1-2 and 1.0); or the keep_n (this may slow down things).
#       re-run and watch the term count here, then the topics later.

# %% [markdown]
# For a smaller dataset, try a minimum of 1 or 2 and a maximum share of 1. Check for empty rows before fitting.

# %% [markdown]
# ## 09. The document–term matrix
#
# Each row is an article, each column is a word, and each cell is a count.

# %% source_label="live-08"
from gensim.matutils import corpus2dense

# Build the whole document-term matrix as a DataFrame: one row per article, one
# column per vocabulary word, each cell a count. corpus2dense fills in the zeros
# (doc2bow stored only the words that occur); vocabulary[i] names the word at id i.
dtm = pd.DataFrame(
    corpus2dense(corpus, num_terms=len(vocabulary)).T.astype(int),
    index=articles["title"],
    columns=[vocabulary[i] for i in range(len(vocabulary))],
)
print(dtm.shape, "= one row per article, one column per word")

# LOOK: the grid is almost all zeros — most words appear in only a few articles.
# TRY:  explore it like any DataFrame — dtm["theatre"].nlargest(5) for the articles
#       using a word most, or dtm.loc["Bankside Gallery"] for one article's counts.
dtm

# QUESTION: 
# Why are there 3500 columns?
# And if you don't have 3500, why not?

# %% [markdown]
# ## 10. Choose k and fit LDA
#
# Choose 3, 4 or 5 topics. Give a reason for your starting value.
#
# We use Gensim because it also lets us score the fit with coherence later, from the same tokenised documents.

# %% source_label="live-09"
from gensim.models import LdaModel

k = 4   # the number of topics to find — the one modelling choice we actually make

# LDA can't read the topics straight off the matrix; it has to ESTIMATE them.
# It begins from a random guess, then improves it by going over the corpus again
# and again: each pass re-estimates every topic's words and every article's topic
# mix, and the two sharpen each other until the guess stops moving much.

# Parameters
#   corpus=corpus       the documents as bag-of-words: a list with one
#                       (word id, count) list per article, exactly what doc2bow
#                       produced in the vocabulary step
#   id2word=vocabulary  the gensim Dictionary mapping word id to word, so the
#                       model can report topics as real words, not id numbers
#   num_topics=k        how many topics to find (k, chosen above)
#   passes=10         how many times it re-reads the corpus to refine the guess. More
#                    passes only improve the fit (the cost is time), so when unsure use
#                    more, not fewer, and stop once the topics stop changing between runs.
#                    A small corpus like ours settles in a handful; big data needs more.
#   random_state=42  the starting guess is random, so every run finds slightly different
#                    topics; fixing the seed gives the whole room one fit to discuss together
# Every other setting (the priors, the update schedule) stays at gensim's default —
# tuning those is a deliberate later step, not something a first model needs.
lda = LdaModel(corpus=corpus, id2word=vocabulary, num_topics=k,
               passes=10, random_state=42)

# %% [markdown]
# ## 11. Read probable and distinctive words
#
# Compare two lists for each topic. Try a different value for the number of words shown.

# %% source_label="live-10"
# lda.get_topics() is gensim's topic-by-word probability table (one row per topic,
# one column per dictionary word, each row summing to 1), labelled with real words.
words = [lda.id2word[i] for i in range(len(lda.id2word))]
beta = pd.DataFrame(lda.get_topics(), columns=words)
frex = frex_scores(beta)              # re-rank the same words by distinctiveness

# For each topic, line up its most probable words beside its most distinctive
# (FREX) ones — one word per cell, ranked top to bottom — so the two lists are
# easy to compare by eye, with the topics sitting side by side.
number_of_words = 10
word_table = {}
for topic_id in range(k):
    word_table[(f"Topic {topic_id}", "probable")] = beta.loc[topic_id].nlargest(number_of_words).index
    word_table[(f"Topic {topic_id}", "FREX")] = frex.loc[topic_id].nlargest(number_of_words).index
word_table = pd.DataFrame(word_table)
word_table.index = range(1, number_of_words + 1)
word_table.index.name = "rank"

# LOOK: within a topic, which words jump up under FREX? Those set it apart.
#       This could be another scenario where you find words you might want to drop.
# TRY:  raise number_of_words, or drop a word that tops every topic by adding it
#       to the stop list earlier and refitting — then watch these lists change.
word_table

# %% [markdown]
# A word that moves up under FREX may help us name the topic. Check that the label also makes sense for the associated articles.

# %% [markdown]
# ## 12. Draw a cloud for each topic
#
# Use each topic's word probabilities to visualise its vocabulary.

# %% source_label="live-12"
# subplots makes a row of k panels; enumerate pairs each topic id with its panel.
fig, axes = plt.subplots(1, k, figsize=(12, 2.6), layout="constrained")
for topic_id, ax in enumerate(axes):
    words = beta.loc[topic_id].nlargest(22)
    cloud.generate_from_frequencies(words.to_dict())
    ax.imshow(cloud)
    ax.set_title(f"Topic {topic_id}")
    ax.axis("off")
plt.show()

# QUESTION:
# Similar to above, are there any words that you see here
# that may not be adding much value to your topic models?
# TRY: 
# Removing them above and re-running
# LOOK: does a word loom large in two clouds? then it is not separating them - check FREX.

# %% [markdown]
# Size is relative within each cloud. Use the FREX table to check which prominent words also distinguish a topic.

# %% [markdown]
# ## 13. Look across all documents
#
# Estimate each document's topic shares. Plot a distribution for every topic across the corpus.
#
# Each panel is one topic, and its shape is the point: a tall bar at 0% with a few documents far out to the right means a *specialised* topic (strong in a handful of articles), while a spread-out pile means a *diffuse* one. (Across: topic share %. Up: number of documents.)

# %% source_label="live-13"
# get_document_topics gives one article's share of every topic — its blend.
# We gather those into a table: one row per article, one column per topic.
rows = []
for counts in corpus:
    mixture = lda.get_document_topics(counts, minimum_probability=0)
    rows.append(dict(mixture))

shares = pd.DataFrame(rows).add_prefix("Topic ")
results = articles.join(shares)
shares.mul(100).hist(bins=range(0, 101, 10), sharex=True, sharey=True,
                    figsize=(9, 4), layout=(2, 3))
plt.tight_layout()
plt.show()

# LOOK: which topics concentrate in a few documents, and which spread thin?
#       A wide, shapeless pile often means a weak or boilerplate topic.
# TRY:  change k back in the fit cell, re-run to here, and see if the shapes sharpen.

# %% [markdown]
# ## 14. Find exemplars of one topic
#
# Rank documents by one topic's estimated share. Read the high-share cases to see what they have in common.

# %% source_label="live-14"
# Rank every article by one topic's share, highest first, and read the top few.
chosen_topic = "Topic 0"
ranked_articles = results.sort_values(chosen_topic, ascending=False)
exemplars = ranked_articles[["title"]].head(5)
exemplars["Topic share (%)"] = ranked_articles[chosen_topic].head(5).mul(100)

# LOOK: do the top four articles share an obvious theme?
# TRY:  set chosen_topic above to another topic and compare. 
# Are its top articles seemingly sensible, or perhaps a mix 
# of topics?
exemplars.round(2)

# %% [markdown]
# We picked these rows because their scores are high. The distribution on the previous slide shows how common such scores are.

# %% [markdown]
# ## 15. Check a label against the text
#
# Want to read the article behind a topic? This pulls up one ranked article. Its text and its topic mix — so you can check the label against what it actually says.

# %% source_label="live-15"
# Show the article at a chosen rank: its title, the start of its text, and its
# topic mix. rank = 0 is the clearest example of chosen_topic; raise it to read a
# less typical article and judge whether the topic's label still fits.

# Choose the ranked number from the previously create article_to_read object
rank = 0
article_to_read = ranked_articles.iloc[rank]

# Print it out
print(article_to_read["title"])
print(article_to_read["text"][:400])  # first 400 characters
print(article_to_read[shares.columns].mul(100).round(2))
# LOOK: do this topic's FREX words actually appear in the article's prose?

# %% [markdown]
# Change `rank` and read another passage. Compare the topic mixture with the words and details you see in the document.

# %% [markdown]
# ## 16. Compare all topics across categories
#
# Each row shows a category's average topic mixture. Include a `category` column in your own CSV if you want this comparison.
#
# Topic columns are mean percentages and sum to about 100% in each row. The final column gives the number of documents contributing to that row.

# %% source_label="live-16"
from IPython.display import display

if "category" in results:
    memberships = results.dropna(subset=["category"]).copy()
    # one article can list several categories separated by "|"; split them, then
    # explode() gives that article one row per category it belongs to.
    memberships["category"] = memberships["category"].str.split("|", regex=False)
    groups = memberships.explode("category").groupby("category")
    # average each category's topic shares to get its typical mixture.
    comparison = groups[shares.columns].mean().mul(100).round(1)
    display(comparison.assign(Documents=groups.size()))
else:
    print("Add a category column to compare document groups.")

# Interpret - what does this tell you?
# Were you hunches about what the topics represented correct?
# LOOK: which category sits mostly in one topic, and which spreads across several?

# %% [markdown]
# ## 17. Fit and score models with three, four and five topics
#
# Use the same corpus, vocabulary and fitting settings for all three models. Score each fit on coherence and exclusivity.
#
# Both scores summarise the ten highest-probability words per topic. For exclusivity, 0 means the words are equally shared across topics, and 1 means they belong entirely to their topic.

# %% source_label="live-17"
from gensim.models import CoherenceModel

models = {}
rows = []
for candidate in [3, 4, 5]:
    # same fitting settings as before, changing only the number of topics, so the
    # scores are comparable across the three models.
    fitted = LdaModel(corpus=corpus, id2word=vocabulary, num_topics=candidate,
                      passes=8, random_state=42)
    models[candidate] = fitted
    # Coherence uses gensim's built-in CoherenceModel (Cᵥ): do each topic's top
    # words tend to occur together across the articles? Higher = more coherent.
    diagnostic = CoherenceModel(model=fitted, texts=model_texts,
                               dictionary=vocabulary, coherence="c_v",
                               topn=10, processes=1)
    # model_exclusivity is our supplied helper (gensim has no exclusivity measure).
    rows.append({"k": candidate, "Coherence (Cᵥ)": diagnostic.get_coherence(),
                 "Exclusivity": model_exclusivity(fitted)})

scores = pd.DataFrame(rows).set_index("k")
scores.round(3)
# LOOK: do coherence and exclusivity point to the same k, or do they disagree?

# %% [markdown]
# ## 18. Plot coherence and exclusivity across k
#
# Which number of topics gives the highest score for each diagnostic?
#
# Both panels use the same horizontal axis. Each diagnostic has its own vertical scale. Compare the peaks and then check the words and articles.

# %% source_label="live-18"
scores.plot(subplots=True, layout=(1, 2), sharey=False, marker="o",
            title=list(scores.columns), legend=False, figsize=(9, 3.6),
            xticks=scores.index, xlabel="Number of topics (k)")
plt.tight_layout()
plt.show()

# What k would you choose?
# LOOK: where does each curve peak, and how big is the change from one k to the next?

# %% [markdown]
# ## 19. Compare topic words at k = 3, 4 and 5
#
# Start with FREX. Switch to `"probability"` to compare the highest-probability words instead.

# %% source_label="live-19"
ranking = "FREX"
word_lists = {}
for candidate in [3, 4, 5]:
    model = models[candidate]
    # each topic's word probabilities for this k (same table we read earlier, per model)
    words = [model.id2word[i] for i in range(len(model.id2word))]
    weights = pd.DataFrame(model.get_topics(), columns=words)
    if ranking == "FREX":
        weights = frex_scores(weights)   # re-rank by distinctiveness, not probability
    topics = []
    for topic_id in range(candidate):
        words = weights.loc[topic_id].nlargest(4).index
        topics.append(", ".join(words))
    word_lists[f"k = {candidate}"] = pd.Series(topics)

pd.DataFrame(word_lists).fillna("")

# What does each topic represent in the different models?
# LOOK: which theme persists across k, which splits in two, which merges or vanishes?

# %% [markdown]
# Match a topic across models by its words and documents. A topic number from one fit can refer to entirely different words in another.

# %% [markdown]
# # Part III: Introduction to GIS

# %% [markdown]
# ## 20. Plot longitude and latitude
#
# Compare libraries, which provide neighbourhood services, with theatres in the West End, grassroots music venues, and commercial galleries.
#
# Each dot is a venue record. The plot needs only two numeric columns.

# %% source_label="live-20"
venues = pd.read_csv(teaching_file("london_cultural_venues_2023.csv"))
colours = {"Libraries": "#156B8A", "Theatre": "#B32016",
           "Music venues grassroots": "#2E8B57",
           "Commercial galleries": "#6A3D9A"}
# .isin(colours) keeps only rows whose venue_type is one of our four categories.
locations = venues[venues["venue_type"].isin(colours)]

fig, ax = plt.subplots(figsize=(7, 4))
for category in colours:
    group = locations[locations["venue_type"].eq(category)]   # one category's rows
    # scatter plots a dot at each (longitude, latitude) pair.
    ax.scatter(group["longitude"], group["latitude"],
               label=category, color=colours[category], s=10, alpha=0.65)

ax.set(xlabel="Longitude", ylabel="Latitude")
ax.legend()
plt.show()

# QUESTIONS:
# Can you see any patterns yet?
# Try dropping (or adding) venues.
# Are some categories concentrated?

# %% [markdown]
# ## 21. Put the same dots on a street map
#
# Folium uses Leaflet to put points on an interactive base map. Use the latitude and longitude we already have.

# %% source_label="live-21"
import folium

basemap = ("https://server.arcgisonline.com/ArcGIS/rest/services/"
           "Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}")
venue_map = folium.Map(location=[51.51, -0.12], zoom_start=10,
                       tiles=basemap,
                       attr="Tiles by Esri, map data by OpenStreetMap contributors")
# itertuples gives one row at a time; each becomes a circle on the map.
for venue in locations.itertuples(index=False):
    folium.CircleMarker(
        [venue.latitude, venue.longitude], radius=3,   # folium wants (lat, lon)
        color=colours[venue.venue_type], fill=True,
        tooltip=venue.name,
    ).add_to(venue_map)

venue_map
# LOOK: describe the clustering (or lack of)

# %% [markdown]
# Blue dots are libraries, red theatres, green grassroots music venues and purple commercial galleries. Zoom in and hover over a point to see the venue name.

# %% [markdown]
# ## 22. Make a heatmap for each category
#
# Compare the same grid and colour scale across the four categories.

# %% source_label="live-22"
import numpy as np
from matplotlib.colors import BoundaryNorm

cell_width = 2_000
x_edges = np.arange(500_000, 564_001, cell_width)
y_edges = np.arange(152_000, 204_001, cell_width)
scale = BoundaryNorm([0, 0.5, 1, 2, 5, 10, 20, 30], ncolors=256)
fig, axes = plt.subplots(2, 2, figsize=(8.5, 7), layout="constrained")
for ax, category in zip(axes.flat, colours):
    group = locations[locations["venue_type"].eq(category)]
    # give each record an equal share of its category, so a cell's total is the
    # percentage of that category falling inside it.
    percent = np.full(len(group), 100 / len(group))
    _, _, _, heat = ax.hist2d(group["easting"], group["northing"],
                             bins=[x_edges, y_edges], weights=percent,
                             cmap="YlGnBu", norm=scale, cmin=0.001)
    ax.set(title=category, aspect="equal")
for ax in axes[1]:
    ax.set_xlabel("Easting (m)")
for ax in axes[:, 0]:
    ax.set_ylabel("Northing (m)")
fig.colorbar(heat, ax=axes, label="% of category per cell")
plt.show()

# LOOK: does this tell a story different from that above?

# %% [markdown]
# Darker cells contain a larger share of that category. Empty cells are white. Try a 4 km cell width. Which pattern is still visible?

# %% [markdown]
# ## 23. Quantifying the spread
#
# The maps show where venues cluster. We can also measure it: how far is each venue from the nearest other venue of its kind?
#
# We measure in metres, so we use the easting and northing columns, not degrees. A smaller median distance means a tighter concentration.

# %% source_label="live-23"
from sklearn.neighbors import NearestNeighbors
import numpy as np

rows = []
for category in colours:
    coords = locations.loc[locations["venue_type"].eq(category),
                           ["easting", "northing"]].to_numpy()
    # n_neighbors=2 because a point's closest neighbour is itself; column 1 is
    # the distance to the nearest OTHER venue of the same type.
    distances, _ = NearestNeighbors(n_neighbors=2).fit(coords).kneighbors(coords)
    nearest = distances[:, 1]
    rows.append({"Category": category, "Venues": len(nearest),
                 "Median nearest (m)": int(np.median(nearest)),
                 "Within 500 m (%)": round((nearest < 500).mean() * 100)})

pd.DataFrame(rows).set_index("Category")

# Let's work through these. Are they meaningful?
# LOOK: which category has the smallest median distance, and does it match the maps?
