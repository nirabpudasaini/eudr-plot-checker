# EUDR plot pre-flight checker and risk triage

A small learning project built while studying the EU Deforestation
Regulation (EUDR, Regulation (EU) 2023/1115) and how companies like
Enveritas verify coffee and cocoa supply chains. Sample data is
illustrative, invented plots near a cocoa area in Ghana.

## Why
Operators placing coffee or cocoa on the EU market must file a Due
Diligence Statement with the geolocation of every plot that supplied
the batch. Errors found at submission are expensive to fix, because
correction means going back to origin. This tool moves error
discovery earlier: pre-flight checks before submission, then risk
triage so reviewers look at the riskiest plots first.

## Run
    python3 -m venv .venv
    source .venv/bin/activate
    python -m pip install shapely
    python checker.py sample_plots.geojson
    python triage.py

## Checks, mapped to the regulation
- Invalid geometry (self-intersecting polygon): cannot describe a plot.
- Duplicate geometry: double-counted land.
- Coordinate precision below 6 decimals: Article 9 format requirement.
  Note: JSON floats erase trailing zeros, so the checker parses with
  Decimal to see the digits as written.
- Point geometry over 4 hectares: plots over 4 ha need a polygon
  tracing the perimeter, 4 ha or less may be a point.
- Declared vs measured area mismatch over 50 percent.
- REVIEW, not FIX: overlap with another plot, and location outside
  the expected sourcing area (possible swapped lat/lon). Suspicious
  is not the same as forbidden, so a human decides.

## Risk triage
Ranks plots by distance to the nearest sample tree-cover-loss point.
Distance is a triage signal, not proof of deforestation. Real systems
check loss inside the polygon against a 31 Dec 2020 forest baseline.
Pre-flight must run before triage: a swapped-coordinate plot in the
ocean ranked LOW, safest of all, because triage on bad data produces
confident nonsense.

## Limits
- Area uses a metres-per-degree approximation, fine at plot scale.
  Production code should reproject to an equal-area CRS.
- Pairwise overlap is O(n^2). At 100,000 plots use a spatial index
  such as shapely STRtree.
- Six-decimal precision is a format rule, about 0.11 m, beyond phone
  GPS accuracy under canopy. Compliance check is not a truth check.
