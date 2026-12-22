"""開發用：看氣象署公開資料（AWS 公開儲存桶）的格式，只留需要的地點。"""
import json, os, urllib.parse, urllib.request, xml.etree.ElementTree as ET
B = "https://cwaopendata.s3.ap-northeast-1.amazonaws.com/"
OUT = "samples"; os.makedirs(OUT, exist_ok=True)
TOWNS = ["恆春", "琉球", "綠島", "蘭嶼", "貢寮", "瑞芳", "巴士海峽", "東沙", "臺灣海峽南部", "臺灣東南部"]
def get(u):
    with urllib.request.urlopen(u, timeout=90) as r: return r.read()
def save(n, o):
    with open(f"{OUT}/{n}", "w", encoding="utf-8") as f:
        f.write(o if isinstance(o, str) else json.dumps(o, ensure_ascii=False, indent=1))
def keys(prefix):
    out, tok, ns = [], "", {"s": "http://s3.amazonaws.com/doc/2006-03-01/"}
    while True:
        u = f"{B}?list-type=2&prefix={prefix}&max-keys=1000" + (f"&continuation-token={urllib.parse.quote(tok, safe='')}" if tok else "")
        t = ET.fromstring(get(u))
        out += [(c.findtext("s:Key", "", ns), c.findtext("s:LastModified", "", ns), c.findtext("s:Size", "", ns)) for c in t.findall("s:Contents", ns)]
        tok = t.findtext("s:NextContinuationToken", "", ns)
        if not tok or len(out) > 5000: return out
allk = []
for p in ["Forecast/", "Observation/O-", "Warning/", "Marine", "Model/M-B0"]:
    try: allk += keys(p)
    except Exception as e: allk.append((p, "ERR", str(e)))
save("keys.txt", "\n".join(" ".join(k) for k in allk if (k[1] >= "2026-12-20" and not k[0].endswith((".xml", ".png", ".jpg", ".kmz", ".tif"))) or k[1] == "ERR"))
def trunc(o, n=2):
    if isinstance(o, dict): return {k: trunc(v, n) for k, v in o.items()}
    if isinstance(o, list): return [trunc(v, n) for v in o[:n]] + ([f"...共{len(o)}筆"] if len(o) > n else [])
    return o
def walk(o, path=""):
    hits = []
    if isinstance(o, dict):
        if any(t in " ".join(str(v) for v in o.values() if isinstance(v, str)) for t in TOWNS): hits.append((path, o))
        for k, v in o.items(): hits += walk(v, f"{path}/{k}")
    elif isinstance(o, list):
        for i, v in enumerate(o): hits += walk(v, f"{path}[{i}]")
    return hits
for key in ["Observation/O-B0075-001.json", "Observation/O-B0076-001.json", "Forecast/F-A0021-001.json", "Forecast/F-A0012-001.json",
            "Forecast/F-A0012-002.json", "Observation/O-A0001-001.json", "Observation/O-A0003-001.json", "Warning/W-C0033-001.json", "Warning/W-C0033-002.json"]:
    n = key.split("/")[1]
    try: d = json.loads(get(B + key))
    except Exception as e: save(n + ".err", repr(e)); continue
    save(n.replace(".json", ".shape.json"), trunc(d))
    save(n.replace(".json", ".hits.json"), [{"path": p, "obj": trunc(o, 10)} for p, o in walk(d)][:40])
