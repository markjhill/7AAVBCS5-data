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
# # Week 11 - spatial relationships and networks
#
# Which London venues are near a docking station, and what does it mean for a station to be central?
#
# Run setup, then follow the numbered stops with the slides. The supplied locator downloads missing teaching data in Colab. The full hire file is about 67 MB. The station centrality calculation may take a short while.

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

# Supplied fictional ties and figure setup.
teaching_edges = pd.DataFrame([['Alice', 'Bob', 10], ['Alice', 'Charlie', 8], ['Alice', 'Diana', 5], ['Alice', 'Frank', 12], ['Bob', 'Charlie', 15], ['Bob', 'Eve', 5], ['Bob', 'Grace', 5], ['Charlie', 'Diana', 13], ['Charlie', 'Frank', 5], ['Charlie', 'Hank', 5], ['Diana', 'Grace', 5], ['Diana', 'Ivy', 10], ['Eve', 'Frank', 5], ['Eve', 'Hank', 5], ['Eve', 'Jack', 1], ['Frank', 'Ivy', 5], ['Frank', 'Karen', 1], ['Grace', 'Jack', 3], ['Grace', 'Leo', 1], ['Hank', 'Karen', 7], ['Hank', 'Ivy', 1], ['Hank', 'Mona', 5], ['Ivy', 'Leo', 1], ['Ivy', 'Nina', 1], ['Jack', 'Mona', 5], ['Jack', 'Oscar', 5], ['Karen', 'Nina', 11], ['Leo', 'Oscar', 11], ['Mona', 'Nina', 13], ['Nina', 'Oscar', 11]], columns=['source', 'target', 'weight'])
G_base = nx.from_pandas_edgelist(teaching_edges, "source", "target")
base_edges = teaching_edges
base_pos = nx.spring_layout(G_base, k=1, iterations=50, seed=1001)
teaching_directed = pd.DataFrame([['Alice', 'Bob'], ['Alice', 'Charlie'], ['Charlie', 'Diana'], ['Bob', 'Eve'], ['Charlie', 'Frank'], ['Diana', 'Grace'], ['Eve', 'Frank'], ['Hank', 'Eve'], ['Frank', 'Ivy'], ['Grace', 'Jack'], ['Karen', 'Hank'], ['Leo', 'Ivy'], ['Jack', 'Mona'], ['Karen', 'Nina'], ['Leo', 'Oscar'], ['Mona', 'Nina'], ['Nina', 'Oscar'], ['Ivy', 'Hank'], ['Frank', 'Alice'], ['Grace', 'Bob'], ['Hank', 'Charlie'], ['Ivy', 'Diana'], ['Jack', 'Eve'], ['Karen', 'Frank'], ['Leo', 'Grace'], ['Mona', 'Hank'], ['Nina', 'Ivy'], ['Oscar', 'Jack'], ['Bob', 'Alice'], ['Charlie', 'Alice'], ['Eve', 'Bob'], ['Frank', 'Charlie'], ['Grace', 'Diana'], ['Ivy', 'Frank']], columns=['source', 'target'])
extra_components = nx.Graph()
extra_components.add_nodes_from(['Alice', 'Bob', 'Charlie', 'Diana', 'Eve', 'Frank', 'Grace', 'Hank', 'Ivy', 'Jack', 'Karen', 'Leo', 'Mona', 'Nina', 'Oscar', 'Peter', 'Quinn', 'Rachel', 'Sam', 'Tom'])
extra_components.add_edges_from([('Alice', 'Bob'), ('Alice', 'Charlie'), ('Alice', 'Diana'), ('Bob', 'Charlie'), ('Bob', 'Eve'), ('Charlie', 'Diana'), ('Charlie', 'Frank'), ('Diana', 'Grace'), ('Eve', 'Frank'), ('Eve', 'Hank'), ('Frank', 'Ivy'), ('Grace', 'Jack'), ('Hank', 'Karen'), ('Ivy', 'Leo'), ('Jack', 'Mona'), ('Karen', 'Nina'), ('Leo', 'Oscar'), ('Mona', 'Nina'), ('Nina', 'Oscar'), ('Rachel', 'Sam'), ('Rachel', 'Tom'), ('Sam', 'Tom')])
extra_clustering = nx.Graph()
extra_clustering.add_nodes_from(['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', '10', '11', '12', '13', '14'])
extra_clustering.add_edges_from([('0', '1'), ('0', '2'), ('1', '2'), ('1', '3'), ('2', '3'), ('2', '4'), ('3', '4'), ('3', '5'), ('4', '5'), ('4', '6'), ('5', '6'), ('5', '7'), ('6', '7'), ('7', '8'), ('7', '9'), ('8', '9'), ('8', '10'), ('9', '10'), ('9', '11'), ('10', '11'), ('10', '12'), ('11', '12'), ('11', '13'), ('12', '13'), ('13', '14')])
extra_bipartite = nx.Graph()
extra_bipartite.add_nodes_from(['Alice', 'Bob', 'Charlie', 'David', 'Eve', 'Reading', 'Gaming', 'Sports'])
extra_bipartite.add_edges_from([('Alice', 'Reading'), ('Alice', 'Gaming'), ('Bob', 'Sports'), ('Bob', 'Gaming'), ('Charlie', 'Reading'), ('David', 'Sports'), ('Eve', 'Gaming'), ('Eve', 'Reading')])
bridges = nx.MultiGraph()
bridges.add_edges_from([("A", "D"), ("A", "D"), ("B", "D"), ("B", "D"),
                       ("C", "D"), ("C", "A"), ("C", "B")])
bridge_pos = {"A": (0, 0), "B": (0, 1), "D": (0, 0.5), "C": (1, 0.5)}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11,
                     "figure.facecolor": "white", "axes.spines.top": False,
                     "axes.spines.right": False})

# %% [markdown]
# ## Jump to a demonstration
#
# | Stop | Demonstration |
# |---|---|
# | 01 | Give the locations a coordinate system |
# | 02 | Find the nearest docking station |
# | 03 | Compare distances across venue categories |
# | 04 | Keep the distant venues on the map |
# | 05 | Draw a buffer around one station |
# | 06a | Creating an empty graph |
# | 06b | Adding Nodes (Alice) |
# | 06c | Adding More Nodes (Bob and Charlie) |
# | 06d | Adding the first edge |
# | 06e | Creating the triangle |
# | 07 | A fifteen-person network |
# | 07a | Follow a path through the graph |
# | 07b | Describe the whole graph |
# | 08 | Aggregate hires into directed edges |
# | 09 | Create the station graph |
# | 09a | Plot the station graph |
# | 10 | Distinguish breadth from volume |
# | 11 | Calculate four scores on the same graph |
# | 12 | Calculate centrality for the station graph |
# | 13 | Inspect stations whose rankings differ |
# | 14 | Draw the same connections two ways (optional) |
# | 15 | Read the station labels behind the drawing (optional) |

# %% [markdown]
# ## 01. Give the locations a coordinate system
#
# Keep the same four venue categories. Use British National Grid for measurements in metres.

# %% source_label="live-01"
# Load the data
venues = pd.read_csv(teaching_file("london_cultural_venues_2023.csv"))
stations = pd.read_csv(teaching_file("stations_2025_with_borough.csv"))

# Choose the categories we're focusing on today
categories = ["Libraries", "Theatre", "Music venues grassroots", "Commercial galleries"]

# One point per category and recorded coordinate pair.
locations = venues[venues["venue_type"].isin(categories)].copy()
locations = locations.dropna(subset=["easting", "northing"])
locations = locations.drop_duplicates(["venue_type", "easting", "northing"])

# Create GeoPandas geometry points and declare the coordinate reference system
# crs="EPSG:27700" = British National Grid (Easting and Northing)
# crs="EPSG:4326" = Lat and long (which we convert to the above with `station_points.to_crs("EPSG:27700")`)
venue_points = gpd.GeoDataFrame(locations,
    geometry=gpd.points_from_xy(locations.easting, locations.northing), crs="EPSG:27700")
located_stations = stations.dropna(subset=["lat", "lon"])
station_points = gpd.GeoDataFrame(located_stations,
    geometry=gpd.points_from_xy(located_stations.lon, located_stations.lat), crs="EPSG:4326")
station_points = station_points.to_crs("EPSG:27700")

# Output our venues and docking stations
print("Venue points:", len(venue_points), "Located stations:", len(station_points))

# %% [markdown]
# ## 02. Find the nearest docking station
#
# A spatial join matches points using their geometry. Retain the distance as a new column.

# %% source_label="live-02"
nearest = gpd.sjoin_nearest(
    venue_points, station_points[["station_name", "geometry"]],
    how="left", distance_col="station_m")
# Equal nearest distances can produce more than one row for a venue.
# Keep one station name alphabetically; its measured distance is unchanged.
nearest = nearest.drop_duplicates("venue_id") # Drop any duplicates
nearest = nearest.sort_values(["station_m"]) # Sort to get order by nearest pairs
nearest[["name", "venue_type", "station_name", "station_m"]].head(4).round(1)

# %% [markdown]
# ## 03. Compare distances across venue categories
#
# Choose a threshold, then compare it with the median distance. 

# %% source_label="live-03"
radius = 500
nearest["within_radius"] = nearest["station_m"].le(radius)
proximity = nearest.groupby("venue_type").agg(
    sites=("venue_id", "size"),
    median_m=("station_m", "median"),
    within_percent=("within_radius", "mean"))
proximity["within_percent"] = 100 * proximity["within_percent"]
proximity.round(1)

# %% [markdown]
# ## 04. Keep the distant venues on the map
#
# Inspect the spatial coverage behind the category comparison. Distant sites remain in view.

# %% source_label="live-04"
fig, ax = plt.subplots(figsize=(7, 5))
station_points.plot(ax=ax, color="lightblue", markersize=5, label="Docking station")
nearest[~nearest.within_radius].plot(ax=ax, color="darkred", markersize=12, 
                                     label=f"Venue beyond {radius:,} m")
nearest[nearest.within_radius].plot(ax=ax, color="darkblue", markersize=9, 
                                    label=f"Venue within {radius:,} m")
ax.set(xlabel="Easting (m)", ylabel="Northing (m)", aspect="equal")
ax.legend(fontsize=8)
plt.tight_layout()
plt.show()

# %% [markdown]
# ## 05. Draw a buffer around one station
#
# A buffer asks which recorded sites lie within a radius of one chosen point.

# %% source_label="live-05"
chosen_station = "Somerset House, Strand"
match = station_points.station_name.eq(chosen_station)
station = station_points[match]
point = station.geometry.iloc[0]
distances = venue_points.distance(point)
nearby = venue_points[distances.le(500)]
buffer = station.geometry.buffer(500)
fig, ax = plt.subplots(figsize=(7, 5))
buffer.plot(ax=ax, color="#DDE9EC", edgecolor="#156B8A")
nearby.plot(ax=ax, color="#B32016", markersize=25)
station.plot(ax=ax, color="#0A2D50", marker="*", markersize=160)
ax.set(aspect="equal", xlabel="Easting (m)", ylabel="Northing (m)")
plt.tight_layout()
plt.show()

# %% [markdown]
# ## 06a. Creating an empty graph
#
#

# %% source_label="live-06a"
G = nx.Graph()
print("Nodes:", G.number_of_nodes())
print("Edges:", G.number_of_edges())

# %% [markdown]
# ## 06b. Adding Nodes (Alice)
#
#

# %% source_label="live-06b"
G.add_node("Alice")
plt.figure(figsize=(5.2, 4.6))
pos = nx.spring_layout(G, seed=1001)
nx.draw(G, pos=pos, with_labels=True,
        node_color="lightblue", node_size=1300, font_size=15)
plt.margins(0.2)
plt.show()

# %% [markdown]
# ## 06c. Adding More Nodes (Bob and Charlie)
#
#

# %% source_label="live-06c"
G.add_node("Bob")
G.add_node("Charlie")
plt.figure(figsize=(5.2, 4.6))
pos = nx.spring_layout(G, seed=1001)
nx.draw(G, pos=pos, with_labels=True,
        node_color="lightblue", node_size=1300, font_size=15)
plt.margins(0.2)
plt.show()

# %% [markdown]
# ## 06d. Adding the first edge
#
#

# %% source_label="live-06d"
G.add_edge("Alice", "Bob")
plt.figure(figsize=(5.2, 4.6))
pos = nx.spring_layout(G, seed=1001)
nx.draw(G, pos=pos, with_labels=True,
        node_color="lightblue", node_size=1300, font_size=15)
plt.margins(0.2)
plt.show()

# %% [markdown]
# ## 06e. Creating the triangle
#
# **Degree** counts a node's direct connections. In this undirected triangle, every node has **degree 2**.

# %% source_label="live-06e"
G.add_edge("Bob", "Charlie")
G.add_edge("Alice", "Charlie")
print("Degree:", dict(G.degree()))
plt.figure(figsize=(5.2, 4.6))
pos = nx.spring_layout(G, seed=1001)
nx.draw(G, pos=pos, with_labels=True,
        node_color="lightblue", node_size=1300, font_size=15)
plt.margins(0.2)
plt.show()

# %% [markdown]
# ## 07. A fifteen-person network
#
# Inspect the supplied edge table, then turn its pairs into a graph.

# %% source_label="live-07"
edges = teaching_edges.copy()
G = nx.from_pandas_edgelist(edges, "source", "target")
print("Nodes:", G.number_of_nodes())
print("Edges:", G.number_of_edges())
pos = nx.spring_layout(G, k=1, iterations=50, seed=1001)
plt.figure(figsize=(6, 5.5))
nx.draw(G, pos=pos, with_labels=True,
        node_color="lightblue", node_size=850, font_size=12)
plt.show()

# %% [markdown]
# ## 07a. Follow a path through the graph
#
# In the fifteen-person graph, find a route from Alice to Oscar using the fewest edges. Trace it before running the code.

# %% source_label="live-07a"
path = nx.shortest_path(G, "Alice", "Oscar")
print("Path:", path)
print("Edges:", nx.shortest_path_length(G, "Alice", "Oscar"))
# Draw the same layout and highlight the route.
path_edges = list(zip(path[:-1], path[1:]))
plt.figure(figsize=(6, 5.5))
nx.draw(G, pos=pos, with_labels=True, node_color="lightblue",
        node_size=850, font_size=12, edge_color="#AAAAAA")
nx.draw_networkx_edges(G, pos, edgelist=path_edges,
                       edge_color="#B32016", width=3)
plt.margins(0.12)
plt.show()

# %% [markdown]
# ## 07b. Describe the whole graph
#
# Summarise the fifteen-person network. These numbers describe the whole graph, rather than one person's position.

# %% source_label="live-07b"
print("Connected components:", nx.number_connected_components(G))
print("Density:", round(nx.density(G), 3))
print("Diameter:", nx.diameter(G))

# %% [markdown]
# ## 08. Aggregate hires into directed edges
#
# Exclude same-station returns for this network. Count each ordered start–end pair.

# %% source_label="live-08"
trips = pd.read_csv(teaching_file("bike_trips_16-31Jul2025_with_borough.csv"))
returns = trips["start_station"].eq(trips["end_station"])
interstation = trips.loc[~returns]
flows = interstation.groupby(["start_station", "end_station"]).size()
flows = flows.reset_index(name="hires")
print("Same-station hires set aside:", returns.sum())
print("Hires retained:", flows.hires.sum())
flows.sort_values("hires", ascending=False).head(4)

# %% [markdown]
# ## 09. Create the station graph
#
# Add the observed stations and the aggregated, weighted connections.

# %% source_label="live-09"
H = nx.from_pandas_edgelist(flows, "start_station", "end_station",
                            edge_attr="hires", create_using=nx.DiGraph())
# Keep every station observed at either endpoint, even if it had only returns.
H.add_nodes_from(trips["start_station"])
H.add_nodes_from(trips["end_station"])
print("Stations:", H.number_of_nodes())
print("Directed connections:", H.number_of_edges())
print("Hires represented:", sum(nx.get_edge_attributes(H, "hires").values()))

# %% [markdown]
# ## 09a. Plot the station graph
#
# Same 797 located stations and links. Only the positions change.
#
# Spring-layout distance has no geographic unit. Geographic axes are metres; three unlocated stations remain in H.

# %% source_label="live-09a"
mapped_graph = H.subgraph(station_points["station_name"]).copy()
sites = station_points.set_index("station_name").loc[list(mapped_graph)]
geographic = dict(zip(sites.index, zip(sites.geometry.x, sites.geometry.y)))
spring = nx.spring_layout(mapped_graph, seed=42, weight=None, iterations=30)
fig, axes = plt.subplots(1, 2, figsize=(11, 4.6))
for ax, positions, title in zip(axes, [spring, geographic],
                               ["Spring layout", "Geographic coordinates (EPSG:27700)"]):
    nx.draw_networkx_edges(mapped_graph, positions, ax=ax, arrows=False,
                           width=0.15, alpha=0.05, edge_color="#627985")
    nx.draw_networkx_nodes(mapped_graph, positions, ax=ax, node_size=9,
                           node_color="#156B8A", linewidths=0)
    ax.set_title(title)
    ax.set_aspect("equal", adjustable="datalim")
    ax.set_rasterization_zorder(2)
axes[0].set_axis_off()
axes[1].set(xlabel="Easting (m)", ylabel="Northing (m)")
axes[1].tick_params(left=True, bottom=True, labelleft=True, labelbottom=True, labelsize=8)
axes[1].ticklabel_format(style="plain", useOffset=False)
plt.tight_layout()
plt.show()

# %% [markdown]
# ## 10. Distinguish breadth from volume
#
# Compare the number of different destinations with the number of hires leaving a station.

# %% source_label="live-10"
activity = pd.DataFrame({
    "out_degree": dict(H.out_degree()),
    "out_strength": dict(H.out_degree(weight="hires")),
    "in_degree": dict(H.in_degree()),
    "in_strength": dict(H.in_degree(weight="hires")),
})
activity.index.name = "station_name"
activity.sort_values("out_strength", ascending=False).head(5)

# %% [markdown]
# ## 11. Calculate four scores on the same graph
#
# Compare the rankings. Each column answers a different structural question.

# %% source_label="live-11"
centrality = pd.DataFrame({
    "degree": nx.degree_centrality(G_base),
    "betweenness": nx.betweenness_centrality(G_base, weight=None),
    "closeness": nx.closeness_centrality(G_base),
    "eigenvector": nx.eigenvector_centrality(G_base, max_iter=1000),
})
centrality.sort_values("betweenness", ascending=False).head(5).round(3)

# %% [markdown]
# ## 12. Calculate centrality for the station graph
#
# Compare the highest-scoring station for each measure. Scores use the full directed graph and unweighted links.

# %% source_label="live-12"
station_scores = pd.DataFrame({
    "degree": nx.in_degree_centrality(H),
    "betweenness": nx.betweenness_centrality(H, weight=None),
    "closeness": nx.closeness_centrality(H, distance=None),
    "eigenvector": nx.eigenvector_centrality(H, weight=None,
                                            max_iter=2000, tol=1e-10),
})
station_scores.index.name = "station_name"
leaders = station_scores.idxmax()
leader_table = pd.DataFrame({"station": leaders, "score": station_scores.max()})
leader_table.round(4)

# %% [markdown]
# ## 13. Inspect stations whose rankings differ
#
# Compare the ranks of the stations that lead at least one measure.

# %% source_label="live-13"
ranks = station_scores.rank(ascending=False, method="min")
chosen_stations = leaders.drop_duplicates()
ranks.loc[chosen_stations].astype(int)

# %% [markdown]
# ## 14. Draw the same connections two ways (optional)
#
# Display the strongest 15 directed flows with available endpoint coordinates. Scores still come from the full graph.

# %% source_label="live-14"
located_names = set(station_points.station_name)
display_flows = flows[flows.start_station.isin(located_names) & flows.end_station.isin(located_names)]
display_flows = display_flows.sort_values(
    ["hires", "start_station", "end_station"], ascending=[False, True, True]).head(15)
draw_graph = nx.from_pandas_edgelist(display_flows, "start_station", "end_station",
                                    edge_attr="hires", create_using=nx.DiGraph())
sites = station_points.set_index("station_name").loc[list(draw_graph)]
geographic = dict(zip(sites.index, zip(sites.geometry.x, sites.geometry.y)))
labels = dict(zip(sorted(draw_graph), range(1, len(draw_graph) + 1)))
fig, axes = plt.subplots(1, 2, figsize=(10, 4.5))
for ax, positions, title in zip(axes, [geographic, nx.spring_layout(draw_graph, seed=42)],
                               ["Geographic coordinates", "Spring layout"]):
    nx.draw(draw_graph, pos=positions, labels=labels, ax=ax, node_color="lightblue",
            node_size=340, font_size=9, arrowsize=12, connectionstyle="arc3,rad=0.12")
    ax.set_title(title)
axes[0].set_aspect("equal")
plt.tight_layout()
plt.show()

# %% [markdown]
# ## 15. Read the station labels behind the drawing (optional)
#
# Check the records behind a displayed node or arrow before interpreting its position.

# %% source_label="live-15"
lookup = pd.Series(labels, name="Map label").sort_values().to_frame()
lookup.index.name = "station_name"
lookup.head(6)

# %% [markdown]
# ## Sources and scope
#
# TfL recorded hires, 16–31 July 2025; Greater London Authority, London Cultural Infrastructure Map 2023 release (captured in spring/summer 2022). Fictional people and ties are a teaching example. [NetworkX centrality documentation](https://networkx.org/documentation/stable/reference/algorithms/centrality.html) and [GeoPandas spatial joins](https://geopandas.org/en/stable/docs/reference/api/geopandas.sjoin_nearest.html).
