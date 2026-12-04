# Week 11 data and representation rules

Underlying sources: TfL Santander Cycles recorded journey data, and the Greater London Authority London Cultural Infrastructure Map 2023 release (spring/summer 2022 capture). The notebooks use the supplied module CSVs. Missing files download automatically from the public [module data repository](https://github.com/markjhill/7AAVBCS5-data).

- `tfl-bike-hire/bike_trips_16-31Jul2025_with_borough.csv`: 443,539 recorded hires starting 16–31 July 2025. One row is an event, not a unique rider. This is neither annual activity nor all London cycling.
- `tfl-bike-hire/stations_2025_with_borough.csv`: 800 station records; 797 have coordinates. The supplied borough assignments were already prepared; their original preparation code and exact upstream TfL download filename are unavailable. No additional provenance is inferred.
- `london_cultural_venues_2023.csv`: 4,434 venue records with category and location fields. The spatial examples retain libraries, theatres, grassroots music venues and commercial galleries, then count an exact easting/northing pair once within a category. This yields 1,027 points. A point recorded in multiple categories can appear in each category.

## Spatial relationships

Station EPSG:4326 coordinates are transformed to EPSG:27700. Venue eastings/northings already use EPSG:27700. Distances and buffers are planar, in metres. The nearest join has no maximum-distance cut-off. Tied nearest stations are reduced to one name alphabetically without changing the distance. A 500 m classification can be changed to inspect sensitivity. A station buffer can contain venues assigned to another station by the nearest join.

These operations do not model walking/cycling routes, river crossings, bike availability, cultural visits or who can reach a venue. The venue snapshot and July 2025 hires are not temporally aligned.

## Network relationships

Set aside 18,904 same-station returns for an inter-station network. Aggregate the remaining 424,635 hires into 150,278 ordered station pairs. Add all observed stations as nodes, including any with only same-station returns. The full graph has 800 nodes and is strongly connected. Coordinates are not a condition for graph inclusion.

In/out-degree counts distinct origins/destinations. In/out-strength sums recorded hires. The four centralities are unweighted and use incoming degree, directed shortest-hop betweenness, inward closeness with reachability scaling, and incoming eigenvector centrality. Successive graph edges do not demonstrate one person's multi-leg trip. Hire counts are not distances for shortest-path algorithms.

The worksheet selects Saturday/Sunday rows first: 19, 20, 26 and 27 July 2025. Its inter-station count is 79,934. Recompute graph measures after filtering. Four-day totals and sixteen-day totals have different denominators.

The first station overview compares spring and British National Grid layouts using the same 797 located stations and 149,289 connections. The three stations without coordinates are omitted from both drawings, while all 800 stations and 150,278 connections remain in the analytical graph.

The optional labelled display selects the fifteen strongest directed flows among pairs with coordinates at both endpoints, breaking ties by station names. Its displayed degree is not the full-network degree. The map and spring layout show the same selected graph.

## Prepared reference tables

`prepare_week11_data.py` recomputes `w11_station_flows.csv.gz`, `w11_weekend_flows.csv.gz` and `w11_station_measures.csv`. The notebooks compute their graphs directly from the public source CSVs, so they do not depend on an unpublished derived file. `preparation.json` records the raw-file hash and calculation rules. The supplied station `trip_ends` field is not used.

Fictional graph examples are supplied teaching constructions, not observations about real people. Their ties are embedded in notebook setup, so they require no extra download.
