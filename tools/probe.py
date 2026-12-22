"""開發用：列出休閒海象預報的所有地點與南部、離島、東北角數值。"""
import json, os, shutil, urllib.request
B = "https://cwaopendata.s3.ap-northeast-1.amazonaws.com/"
shutil.rmtree("samples", ignore_errors=True); os.makedirs("samples")
def get(k):
    with urllib.request.urlopen(B + k, timeout=120) as r: return json.loads(r.read())
def save(n, o):
    with open(f"samples/{n}", "w", encoding="utf-8") as f: json.dump(o, f, ensure_ascii=False, indent=0)
d = get("Model/M-B0078-001.json")["cwaopendata"]["dataset"]
loc = {}
for x in d["location"]:
    k = x["LocationCode"]
    loc.setdefault(k, {"name": x["LocationName"], "lon": x["Longitude"], "lat": x["Latitude"], "v": []})["v"].append(
        [x["DateTime"][5:13], x["SignificantWaveHeight"], x["WaveDirectionForecast"], x["WavePeriod"], x["OceanCurrentDirectionForecast"], x["OceanCurrentSpeed"]])
save("spots.json", {k: [v["name"], v["lon"], v["lat"], len(v["v"])] for k, v in loc.items()})
def near(v): 
    lo, la = float(v["lon"]), float(v["lat"])
    return la < 22.75 or (la > 24.95 and lo > 121.6) or lo < 119.9
save("spots_near.json", {k: v for k, v in loc.items() if near(v)})
t = get("Forecast/F-A0021-001.json")["cwaopendata"]["Resources"]["Resource"]
save("tide_meta.json", {k: v for k, v in t.items() if k != "Data"})
names = {}
for x in t["Data"]["TideForecasts"]:
    L = x["Location"]; days = L["TimePeriods"]["Daily"]
    names[L["LocationId"]] = [L["LocationName"], L.get("Longitude"), L.get("Latitude"), days[0]["Date"], days[-1]["Date"], len(days)]
save("tide_all.json", names)
