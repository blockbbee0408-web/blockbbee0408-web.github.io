"""開發用：看鄉鎮沿海預報與海象觀測的格式。"""
import json, os, shutil, urllib.request
B = "https://cwaopendata.s3.ap-northeast-1.amazonaws.com/"
shutil.rmtree("samples", ignore_errors=True); os.makedirs("samples")
TOWNS = ["恆春", "琉球", "綠島", "蘭嶼", "貢寮", "瑞芳", "望安", "馬公"]
def get(k):
    with urllib.request.urlopen(B + k, timeout=90) as r: return json.loads(r.read())
def save(n, o):
    with open(f"samples/{n}", "w", encoding="utf-8") as f: json.dump(o, f, ensure_ascii=False, indent=1)
def trunc(o, n):
    if isinstance(o, dict): return {k: trunc(v, n) for k, v in o.items()}
    if isinstance(o, list): return [trunc(v, n) for v in o[:n]] + ([f"...共{len(o)}筆"] if len(o) > n else [])
    return o
def names(o, out):
    if isinstance(o, dict):
        for k, v in o.items():
            if isinstance(v, str) and ("Name" in k or "name" in k): out.append(v)
            else: names(v, out)
    elif isinstance(o, list):
        for v in o: names(v, out)
    return out
idx = {}
for i in range(1, 46):
    k = f"Forecast/F-A0037-{i:03d}.json"
    try: d = get(k)
    except Exception as e: idx[k] = repr(e); continue
    if i == 1: save("A0037-001.shape.json", trunc(d, 2))
    ns = list(dict.fromkeys(names(d, [])))
    idx[k] = [n for n in ns if len(n) < 30][:30]
    if any(t in n for n in ns for t in ("恆春",)): save("hengchun.json", d)
save("index.json", idx)
