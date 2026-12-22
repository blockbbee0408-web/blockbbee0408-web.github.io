import json, urllib.request
B = "https://cwaopendata.s3.ap-northeast-1.amazonaws.com/"
d = json.loads(urllib.request.urlopen(B + "Observation/O-B0076-001.json", timeout=90).read())
out = []
def walk(o):
    if isinstance(o, dict):
        if "StationID" in o: out.append([o["StationID"], o["StationName"], o.get("Town", {}).get("TownName"), o.get("Area", {}).get("AreaName")])
        else: [walk(v) for v in o.values()]
    elif isinstance(o, list): [walk(v) for v in o]
walk(d)
json.dump(out, open("sea/areas_check.json", "w"), ensure_ascii=False)
