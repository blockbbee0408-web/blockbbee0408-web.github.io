"""開發用：列出藍色公路航線、育樂預報種類、浮標觀測壓縮檔內容。"""
import io, json, os, shutil, urllib.request, zipfile
B = "https://cwaopendata.s3.ap-northeast-1.amazonaws.com/"
shutil.rmtree("samples", ignore_errors=True); os.makedirs("samples")
def raw(k):
    with urllib.request.urlopen(B + k, timeout=120) as r: return r.read()
def save(n, o):
    with open(f"samples/{n}", "w", encoding="utf-8") as f: json.dump(o, f, ensure_ascii=False, indent=1)
def trunc(o, n):
    if isinstance(o, dict): return {k: trunc(v, n) for k, v in o.items()}
    if isinstance(o, list): return [trunc(v, n) for v in o[:n]] + ([f"...共{len(o)}筆"] if len(o) > n else [])
    return o
routes = {}
for i in range(1, 46):
    k = f"Forecast/F-A0037-{i:03d}.json"
    try:
        d = json.loads(raw(k))["cwaopendata"]["dataset"]
        p = {x["parameterName"]: x["parameterValue"] for x in d["datasetInfo"]["parameterSet"]["parameter"]}
        codes = list(dict.fromkeys(x["LocationCode"] for x in d["location"]))
        first = {c: next(x for x in d["location"] if x["LocationCode"] == c and x["DateTime"].endswith("T09:00:00+08:00")) for c in codes}
        routes[f"{i:03d}"] = {**p, "發布": d["datasetInfo"]["IssueTime"], "起": d["datasetInfo"]["StartTime"], "迄": d["datasetInfo"]["EndTime"], "段": {c: [v["SignificantWaveHeight"], v["BeaufortScale"], v["WavePeriod"]] for c, v in first.items()}}
    except Exception as e: routes[f"{i:03d}"] = repr(e)
save("routes.json", routes)
fun = {}
for i in (1, 3, 5, 13, 15, 19, 25, 31, 37, 39, 43, 49, 51, 55, 57, 61, 63, 67, 69, 74, 76, 80, 82):
    k = f"Forecast/F-B0053-{i:03d}.json"
    try:
        d = json.loads(raw(k)); s = json.dumps(d, ensure_ascii=False)
        fun[f"{i:03d}"] = {"has": {t: s.count(t) for t in ("恆春", "後壁湖", "墾丁", "南灣", "小琉球", "綠島", "蘭嶼", "浪高", "Wave")}, "head": json.dumps(trunc(d, 1), ensure_ascii=False)[:700]}
    except Exception as e: fun[f"{i:03d}"] = repr(e)
save("fun.json", fun)
z = zipfile.ZipFile(io.BytesIO(raw("Observation/O-B0075-001.zip")))
save("zip.json", [[i.filename, i.file_size, str(i.date_time)] for i in z.infolist()][:60])
n = [i.filename for i in z.infolist() if i.filename.endswith(".json")]
if n:
    d = json.loads(z.read(n[0])); save("sea_obs.shape.json", trunc(d, 2))
    def find(o):
        if isinstance(o, dict):
            if o.get("Station", {}).get("StationID") if isinstance(o.get("Station"), dict) else False: return [o]
            return [y for v in o.values() for y in find(v)]
        if isinstance(o, list): return [y for v in o for y in find(v)]
        return []
    L = find(d); save("sea_obs.stations.json", [[x["Station"]["StationID"], len(json.dumps(x))] for x in L])
    save("sea_obs.pick.json", [trunc(x, 3) for x in L if x["Station"]["StationID"] in ("C4Q03", "46759A", "46714D", "C4Q01", "C6S94", "46761F", "1676", "C4S01", "46694A", "46708A", "46699A")])
