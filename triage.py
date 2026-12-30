import json, math
from shapely.geometry import shape

def distance_km(a, b):
    # Approximate: degrees to km, longitude shrunk by cos(latitude).
    lat = math.radians((a.y + b.y) / 2)
    dx = (a.x - b.x) * 111.32 * math.cos(lat)
    dy = (a.y - b.y) * 110.57
    return math.hypot(dx, dy)

plots = json.load(open("sample_plots.geojson"))["features"]
losses = json.load(open("sample_loss.geojson"))["features"]

rows = []
for f in plots:
    geom = shape(f["geometry"])
    centre = geom.centroid
    nearest = min(losses, key=lambda l: distance_km(centre, shape(l["geometry"])))
    dist = distance_km(centre, shape(nearest["geometry"]))
    year = nearest["properties"]["year"]
    if dist < 0.5:
        risk = "HIGH"
    elif dist < 2:
        risk = "MEDIUM"
    else:
        risk = "LOW"
    rows.append((dist, f["properties"]["plot_id"], risk, year))

print("Reviewer queue, riskiest first:")
for dist, plot_id, risk, year in sorted(rows):
    print(f"{plot_id} {risk} nearest tree-cover loss {dist:.2f} km away, {year}")
