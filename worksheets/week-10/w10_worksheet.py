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
# # Week 10 - Topics in London theatre reviews
#
# **What patterns do you find in these reviews, and how does changing one modelling choice affect your interpretation?**
#
# Run the two setup cells. Work through Parts 1–5 in order. A few reminders from the lecture:
#
# - be prepared to iterate over the modelling process
# - keep notes from each fit before making changes (e.g., adding to the stop list)
#
# The supplied CSV has one review per row. The helper function below tries to load it off the internet, but if you have any issues loading it, ask for help!
#
# Open `w10_lecture_live_coding.ipynb` alongside this one. Copy the code from the named stops into the cells below and adapt it to the reviews. Run the supplied code in Part 1 first. The name `articles` is already set for the lecture code.

# %%
# Loading/installing packages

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
# Pulling data from GitHub

from pathlib import Path
from urllib.request import urlretrieve

DATA_PATHS = {"w10_theatre_reviews.csv.gz": "worksheets/week-10/data/w10_theatre_reviews.csv.gz"}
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


# Creating a user defined FREX function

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


# Creating a user defined exclusivity function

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
# The CSV contains **3,660 reviews** from 2010–20. For each play–venue–year combination, we have one journalism review and one review from a theatre blog or website. The two rows share a `pair_id`. That gives us fairly comparable subjects, though a play, venue and year may include more than one run.
#
# Run the cells. In pair 186, both critics review *Bat Out of Hell*.
#
# **Try to identify at least one detail they both discuss and one difference in the way they write about it.** Think about the implications these differences may or may _not_ have for topic modeling.
#
# Change the pair number if you want to see another example.

# %%
# Load pandas and the data

import pandas as pd

reviews = pd.read_csv(teaching_file("w10_theatre_reviews.csv.gz"))
articles = reviews  # The lecture code uses this name for its documents.
print(reviews.shape)
print(reviews["category"].value_counts())
reviews[["pair_id", "title", "source", "venue", "year"]].head()

# %%
pair_to_read = 186
pair = reviews.loc[reviews["pair_id"].eq(pair_to_read)]

for review in pair.itertuples(index=False):
    print(review.title, "·", review.source, "·", review.venue, "·", review.year)
    print(review.text[:650]) # you can make this number whatever you want - 650 just truncates it slightly
    print()

article_row = pair.index[0]
article = articles.iloc[article_row]

# %% [markdown]
# **Your notes**

# %% [markdown]
# ## Part 2. Decide what the model sees
#
# Gensim's built-in list contains common English words. Run this cell to see exactly which words it removes. The extra stop list you build later is separate.

# %%
from gensim.parsing.preprocessing import STOPWORDS

print(sorted(STOPWORDS))

# %% [markdown]
# **Tokenise and count.** Copy stops 03 and 04. Use the most frequent words to choose one candidate for an extra stop word.

# %%
# Bring over stops 03 and 04 and run them on the reviews.

# %% [markdown]
# **Read the word in context.** Adapt stop 05 to your candidate. Write down reasons to keep it and to remove it. What distinction might the model lose without it?

# %%
# Bring over stop 05 and set keyword to the word you want to check.

# %% [markdown]
# **Your notes**

# %% [markdown]
# **Set a baseline.** Copy stop 06. Start with an empty extra stop list, so you have a fit to compare with your own decision later. If you copy the before/after display, delete those display lines or change the words it shows.

# %%
# Bring over stop 06 and start with extra_stopwords = set().

# %% [markdown]
# **Build the counts.** Copy stops 08 and 09. Use their vocabulary settings for the baseline and show a small part of the document–term matrix. How many documents have no retained terms? What does one cell in your table mean?

# %%
# Bring over stops 08 and 09. Show a small slice of dtm.

# %% [markdown]
# **Your notes**

# %% [markdown]
# ## Part 3. Fit and interpret one model
#
# Start with four topics. Fit **one model on both review types**, so their topic shares are comparable.

# %% [markdown]
# **Fit LDA.** Copy stop 10 and keep its seed and number of passes.

# %%
# Bring over stop 10 and set k to 4.

# %% [markdown]
# **Read the word lists.** Copy stop 11. Pick a topic you could use to compare the reviews. Find two words that help distinguish it and propose a label.

# %%
# Bring over stop 11 and compare the probable and FREX word lists.

# %% [markdown]
# **Find and read examples.** Use a separate cell for each step.
#
# 1. Copy step 13 to calculate a topic mixture for every review and plot the distributions.
# 2. Copy step 14 and set `chosen_topic` to the topic you want to check. Keep the name `ranked_articles`. Run the supplied cell immediately below it to see the rank, source and pair ID for those same reviews.
# 3. Copy step 15 to read the highest-ranked review. Use the number from the `rank` column of the supplied table. Set `rank = 0` for the first review and `rank = 1` for the second. Compare their openings and topic shares.
# 4. If you need more context, copy the keyword search from Part 2. Search `article_to_read["text"]` to look for a word in the full text of the review you selected. What do the passages suggest about your label?

# %%
# Step 13. Calculate and plot topic shares.

# %%
# Step 14. Choose a topic and rank the reviews.

# %%
# Show workshop metadata for the same reviews ranked in Step 14.
details = ranked_articles[["pair_id", "title", "source", "category"]].head(5).copy()
details["Topic share (%)"] = ranked_articles[chosen_topic].head(5).mul(100)
details = details.reset_index(drop=True)
details["rank"] = details.index
details[["rank", "pair_id", "title", "source", "category", "Topic share (%)"]].round(2)

# %%
# Step 15. Read a high-share review and its topic mixture.

# %%
# Optional. Look up a word in the full review.

# %% [markdown]
# **Your notes**

# %% [markdown]
# ## Part 4. Check your interpretation
#
# In Part 3, you made a provisional interpretation of what your topic might represent. Now read another review and check whether it supports that interpretation or gives you a reason to change it.

# %% [markdown]
# **Compare topic shares.** Use stop 16 to get both groups' mean shares. Does the comparison help you understand your chosen topic? You may find similar shares in both groups.

# %%
# Bring over stop 16 and compare the two review types.

# %% [markdown]
# **Look for a case that tests your label.** Use a `pair_id` from the reviews you have read and adapt the selection from Part 1. Compare the two reviews' shares for your topic and read a passage from each. Does the second review support your interpretation or give you a reason to revise it?

# %%
# Use the filter from Part 1 on results and choose the columns you want to compare.

# %% [markdown]
# **Your notes**

# %% [markdown]
# ## Part 5. Change one choice and check the finding
#
# Choose one thing to change. You could revise the extra stop list using what you found in context, change a vocabulary threshold, or try a different `k`. Explain why you chose it and what you expect to see. Keep the other settings fixed.
#
# Make the change in Part 2 or Part 3 and rerun from that cell through Part 4. Match topics across fits using words and reviews. A topic may get a different number, split, or become difficult to find.
#
# **Write your finding.** Explain an interpretation you can support with the topic words and a passage. Say what you changed, what happened after you refitted, and whether you kept or revised your interpretation. Use a topic share or a group comparison where it helps support your point.

# %% [markdown]
# **Your notes**

# %% [markdown]
# ## If you finish early
#
# Try a change you haven't tested yet. Use stops 17–19 if you want to compare diagnostic scores and word lists across different numbers of topics. Decide whether the additional detail helps your interpretation.

# %% [markdown]
# ## Source
#
# Mylène Maignant, Damien Pellé, Gaëtan Brison and Thierry Poibeau, [Drama Critiques’ Database](https://doi.org/10.5281/zenodo.6799656), 2022. CC BY 4.0. The CSV retains publication, reviewer, title and date where supplied. See the accompanying data notes for the selection rules.
