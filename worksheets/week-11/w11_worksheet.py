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
# # Week 11 — proximity and station connections
#
# Which recorded venues are near a docking station, and how does our definition of centrality change the station comparison?
#
# Run setup, then use the numbered stops in the Week 11 live notebook to fill the code cells. Change one analytical choice at a time and keep a short record of the result. The supplied locator downloads missing data in Colab; the full hire file is about 67 MB.

# %%
from importlib.metadata import PackageNotFoundError, version
import subprocess
import sys
from packaging.version import Version

for package, minimum in (("networkx", "3.3"), ("geopandas", "1.0")):
    try:
        installed = Version(version(package)) >= Version(minimum)
    except PackageNotFoundError:
        installed = False
    if not installed:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-q",
                               f"{package}>={minimum}"])

# %%
from pathlib import Path
from urllib.request import urlretrieve
import pandas as pd
import networkx as nx
import geopandas as gpd
import matplotlib.pyplot as plt
from IPython.display import display

DATA_PATHS = {
    "london_cultural_venues_2023.csv": "london_cultural_venues_2023.csv",
    "stations_2025_with_borough.csv": "tfl-bike-hire/stations_2025_with_borough.csv",
    "bike_trips_16-31Jul2025_with_borough.csv": "tfl-bike-hire/bike_trips_16-31Jul2025_with_borough.csv",
}
DATA_REPO = "https://raw.githubusercontent.com/markjhill/7AAVBCS5-data/main/"

def teaching_file(name):
    relative = Path(DATA_PATHS[name])
    for parent in (Path.cwd(), *Path.cwd().parents):
        for candidate in (parent / "data" / relative, parent / relative,
                          parent / "data" / name, parent / name):
            if candidate.is_file():
                return candidate
    target = Path.cwd() / "data" / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(name + ".part")
    try:
        urlretrieve(DATA_REPO + relative.as_posix(), temporary)
    except Exception as error:
        temporary.unlink(missing_ok=True)
        raise FileNotFoundError(f"Could not load {name}. Check your internet connection "
                                "or keep the supplied data folder beside the notebook.") from error
    temporary.replace(target)
    return target

# %% [markdown]
# ## 1. Compare a spatial relationship
#
# Use stops **01–03** to find each selected venue's nearest docking station. Start with the lecture's four categories and 500-metre threshold.
#
# Read a few named venues in the joined table. Which comparison can you support with both a typical distance and a percentage? Explain what we counted once at a recorded coordinate pair.

# %% exercise_hint="# Stop 01: read the venue and station tables and put their points in the same projected CRS."
# Stop 01: read the venue and station tables and put their points in the same projected CRS.

# %% exercise_hint="# Stop 02: join each venue to its nearest station, keeping its distance."
# Stop 02: join each venue to its nearest station, keeping its distance.

# %% exercise_hint="# Stop 03: compare the category medians and percentages within 500 m."
# Stop 03: compare the category medians and percentages within 500 m.

# %% [markdown]
# Change the threshold to **1,000 metres**, keeping the sites and stations fixed. Compare the percentages. Explain why this changes a classification without changing any of the measured distances.

# %% exercise_hint="# Adapt stop 03 for 1,000 m. Keep the first summary as proximity and name this one proximity_1000."
# Adapt stop 03 for 1,000 m. Keep the first summary as proximity and name this one proximity_1000.

# %% [markdown]
# Use stop **05** to inspect one named station's buffer. Choose a station from `station_points`, then change the radius or the station once. Which venue points enter or leave? Does every point in this buffer have this station as its nearest station?

# %% exercise_hint="# Stop 05: choose a station, draw its 500 m buffer and inspect nearby venue points."
# Stop 05: choose a station, draw its 500 m buffer and inspect nearby venue points.

# %% [markdown]
# ## 2. Define a network for a different observation window
#
# The lecture used all sixteen days. Now use just the four **weekend days** in the extract: 19, 20, 26 and 27 July 2025.
#
# Use stops **08–09**. Filter the hires first, then set aside same-station returns, aggregate the ordered pairs and create a directed graph. Add every station observed in the selected rows, including any station whose only hires are returns.
#
# Print the selected dates and the number of hires before and after setting aside returns. What does one graph edge now mean?

# %% exercise_hint="# Adapt stops 08\u201309. Keep Saturday and Sunday rows in selected; aggregate them into flows and create H."
# Adapt stops 08–09. Keep Saturday and Sunday rows in selected; aggregate them into flows and create H.

# %% [markdown]
# Use stop **10** to compare connection breadth with hire volume. Sort first by out-strength, then by out-degree. Select two stations whose positions differ and explain what each count measures.
#
# These are totals across four days. Do not compare them directly with sixteen-day totals as if the observation periods were equal. A change in station rank can still be described, with both network boundaries stated.

# %% exercise_hint="# Stop 10: create activity with in/out-degree and in/out-strength, then inspect two rankings."
# Stop 10: create activity with in/out-degree and in/out-strength, then inspect two rankings.

# %% [markdown]
# ## 3. Compare four meanings of centrality
#
# Use stop **12** on your weekend graph, then stop **13** to inspect the ranks. Keep the four centralities unweighted so their edge rule stays consistent. The hire counts remain available in the separate strength columns.
#
# Before interpreting closeness, inspect whether the graph is strongly connected. If it is not, some directed paths do not exist. NetworkX's default inward closeness includes a scaling for the share of nodes that can reach each station.

# %% exercise_hint="# Check nx.is_strongly_connected(H), then use stop 12 to calculate the four station_scores columns."
# Check nx.is_strongly_connected(H), then use stop 12 to calculate the four station_scores columns.

# %% exercise_hint="# Stop 13: compare ranks within degree, betweenness, closeness and eigenvector centrality."
# Stop 13: compare ranks within degree, betweenness, closeness and eigenvector centrality.

# %% [markdown]
# Choose two stations and complete four sentences:
#
# - Incoming degree is relevant if I want to know …
# - Betweenness is relevant if I want to know …
# - Inward closeness is relevant if I want to know …
# - Incoming eigenvector centrality is relevant if I want to know …
#
# Use their ranks to explain one difference. If the same station ranks highly in several measures, explain why this does not make the concepts identical.

# %% [markdown]
# ## 4. Check the drawing against the full graph
#
# Use optional live-notebook stops **14–15** on the weekend flows. Keep the strongest fifteen directed connections with coordinates for both endpoints. Compare their geographic drawing with the spring layout.
#
# Explain why a node can move on the screen without any of its centrality scores changing. State which graph supplied the scores and which edges were selected for the picture.

# %% exercise_hint="# Stop 14: select display_flows and draw the same nodes and edges geographically and with spring layout."
# Stop 14: select display_flows and draw the same nodes and edges geographically and with spring layout.

# %% exercise_hint="# Stop 15: inspect the station-name lookup behind the numbered labels."
# Stop 15: inspect the station-name lookup behind the numbered labels.

# %% [markdown]
# ## 5. Write a bounded finding
#
# Write a short paragraph that connects one question to your evidence. Include a named place, a measured distance or a station rank, and the observation window or radius. Explain what changed after your analytical choice and one claim these records cannot establish.
#
# You can focus on the proximity comparison or the network comparison. Use the code and the named records to support the explanation.

# %% [markdown]
# ## Data and methods
#
# TfL, supplied recorded-hire extract, 16–31 July 2025. Greater London Authority, London Cultural Infrastructure Map 2023 release, captured in spring/summer 2022. See the accompanying data notes for source boundaries and the site rule.
#
# [GeoPandas nearest joins](https://geopandas.org/en/stable/docs/reference/api/geopandas.sjoin_nearest.html); [NetworkX centrality](https://networkx.org/documentation/stable/reference/algorithms/centrality.html).
