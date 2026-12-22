"""開發用：海面預報地區、特報、浮標觀測的實際內容。"""
import io, json, os, shutil, urllib.request, zipfile
B = "https://cwaopendata.s3.ap-northeast-1.amazonaws.com/"
shutil.rmtree("samples", ignore_errors=True); os.makedirs("samples")
def raw(k):
    with urllib.request.urlopen(B + k, timeout=120) as r: return r.read()
def save(n, o):
    with open(f"samples/{n}", "w", encoding="utf-8") as f: f.write(o if isinstance(o, str) else json.dumps(o, ensure_ascii=False, indent=1))
d = json.loads(raw("Forecast/F-A0012-001.json"))
L = d["cwaopendata"]["Dataset"]["Locations"]["Location"]
save("areas.json", [x["LocationName"] for x in L])
save("area_pick.json", [x for x in L if x["LocationName"] in ("枋寮恆春沿海", "綠島蘭嶼海面", "宜蘭蘇澳沿海", "新竹鹿港沿海") or "基隆" in x["LocationName"] or "臺東" in x["LocationName"]])
save("warn1.json", json.loads(raw("Warning/W-C0033-001.json")))
z = zipfile.ZipFile(io.BytesIO(raw("Observation/O-B0075-001.zip")))
save("zipnames.txt", " ".join(i.filename for i in z.infolist()))
for n in ("C4Q03", "46759A", "46714D", "C4Q01", "C6S94", "C4S01", "1676", "46694A", "4S21", "C6S62"):
    f = n + ".xml"
    if f in z.namelist():
        t = z.read(f).decode("utf-8", "replace"); save(n + ".head.xml", t[:2600]); save(n + ".tail.xml", t[-1500:])
tide = json.loads(raw("Forecast/F-A0021-001.json"))
save("tide_names.json", [x["Location"]["LocationName"] for x in tide["cwaopendata"]["Resources"]["Resource"]["Data"]["TideForecasts"]])
