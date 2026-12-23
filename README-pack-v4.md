# Pack v4 (apply after pack-v3 and v3b)

- Charts: hover / tap / arrow-key tooltips and a legend on Value History, Age Curve and Compare.
- Player page: "Value Rank In Peer Group" tile (e.g. Top 1%, #1 of 651). Needs the batch predictions table with peer_group (already in contract v3).
- The "?" next to the flag now also says that players near the 200m value ceiling rarely flag Rising.

Steps: unzip at repo root, `cd backend && python -m pytest -q` (expect 52 passed), restart uvicorn, `npm run build`.
No new data files and no new packages.
