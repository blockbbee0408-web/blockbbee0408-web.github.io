import io, json, urllib.request, zipfile
import xml.etree.ElementTree as ET
B = "https://cwaopendata.s3.ap-northeast-1.amazonaws.com/"
NS = "{urn:cwa:gov:tw:cwacommon:0.1}"
z = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(B + "Observation/O-B0075-001.zip", timeout=90).read())); out = {}
for n in ("OAC007", "A6S01", "OAC003", "1496", "46759A", "C4Q03", "46694A", "46714D"):
    if n + ".xml" not in z.namelist(): out[n] = "無檔案"; continue
    rows = []
    for t in ET.fromstring(z.read(n + ".xml")).iter(NS + "StationObsTime"):
        v = {e.tag.replace(NS, ""): e.text for e in t.iter() if e.text and e.text.strip() not in ("", "None", "-")}
        if len(v) > 1: rows.append([v.get(k) for k in ("DataTime", "WaveHeight", "WavePeriod", "SeaTemperature", "WindScale", "MaximumWindScale", "CurrentSpeedInKnots", "CurrentDirectionDescription", "TideHeight")])
    out[n] = rows
json.dump(out, open("sea/st2.json", "w"), ensure_ascii=False)
