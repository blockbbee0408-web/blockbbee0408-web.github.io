"""開發用：波浪模式格點、測站最新值、跨網域讀取。"""
import io, json, os, shutil, urllib.request, zipfile
import xml.etree.ElementTree as ET
B = "https://cwaopendata.s3.ap-northeast-1.amazonaws.com/"
shutil.rmtree("samples", ignore_errors=True); os.makedirs("samples")
def req(k, **h):
    r = urllib.request.urlopen(urllib.request.Request(B + k, headers=h), timeout=120)
    return r.headers, r.read()
def save(n, o):
    with open(f"samples/{n}", "w", encoding="utf-8") as f: f.write(o if isinstance(o, str) else json.dumps(o, ensure_ascii=False, indent=1))
def trunc(o, n, s=400):
    if isinstance(o, dict): return {k: trunc(v, n, s) for k, v in o.items()}
    if isinstance(o, list): return [trunc(v, n, s) for v in o[:n]] + ([f"...共{len(o)}筆"] if len(o) > n else [])
    if isinstance(o, str) and len(o) > s: return o[:s] + f"...共{len(o)}字"
    return o
h, b = req("Model/M-B0078-001.json")
save("wave_head.txt", b[:3000].decode("utf-8", "replace")); d = json.loads(b); save("wave_shape.json", trunc(d, 2))
h, b = req("Forecast/F-A0012-001.json", Origin="https://blockbbee0408-web.github.io")
save("cors.json", dict(h.items()))
_, b = req("Observation/O-B0075-001.zip")
z = zipfile.ZipFile(io.BytesIO(b)); out = {}
NS = "{urn:cwa:gov:tw:cwacommon:0.1}"
for n in ("C4Q03", "46759A", "46714D", "C4Q01", "C6S94", "C4S01", "1676", "46694A", "4S21", "C4A02", "C4A05", "46735A"):
    if n + ".xml" not in z.namelist(): out[n] = "無檔案"; continue
    r = ET.fromstring(z.read(n + ".xml")); rows = []
    for t in r.iter(NS + "StationObsTime"):
        v = {e.tag.replace(NS, ""): e.text for e in t.iter() if e.text and e.text.strip() not in ("", "None", "-")}
        if len(v) > 1: rows.append(v)
    out[n] = {"n": len(rows), "first": rows[:2], "last": rows[-1:]}
save("stations.json", out)
save("file.csv", z.read("file.csv").decode("utf-8", "replace")[:3000]); save("schema.csv", z.read("schema-file.csv").decode("utf-8", "replace")[:3000])
