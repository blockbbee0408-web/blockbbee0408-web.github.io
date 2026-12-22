#!/usr/bin/env python3
"""把中央氣象署的公開資料整理成海況卡用的 sea/now.json 和 sea/tide.json。

由 .github/workflows/sea-data.yml 每小時執行一次，只用 Python 內建功能，不需要金鑰。
任何一份資料抓不到或內容不對，就沿用上一次的，不會把好的資料蓋掉。
浪高預報超過 30 小時沒有更新，排程才會顯示失敗（GitHub 會寄信通知）。

資料集：M-B0078-001 休閒娛樂海氣象預報、F-A0012-001 海面天氣預報、
F-A0021-001 潮汐預報、O-B0075-001 即時海況、W-C0033-001 天氣特報。
"""
import io, json, os, re, sys, time, urllib.request, zipfile
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://cwaopendata.s3.ap-northeast-1.amazonaws.com/"
NS = "{urn:cwa:gov:tw:cwacommon:0.1}"
TW = timezone(timedelta(hours=8))
NOW = datetime.now(TW)
TODAY = NOW.strftime("%Y-%m-%d")
KEEP = (NOW - timedelta(days=1)).strftime("%Y-%m-%d")  # 留到昨天，潮汐曲線左邊要接得起來


def get(key):
    for i in range(3):
        try:
            req = urllib.request.Request(BASE + key, headers={"User-Agent": "sea-card (blockbbee0408-web.github.io)"})
            with urllib.request.urlopen(req, timeout=90) as r:
                return r.read()
        except Exception:
            if i == 2:
                raise
            time.sleep(5 * (i + 1))


def num(v):
    try:
        return float(str(v).strip())
    except (TypeError, ValueError):
        return None


def aslist(v):
    return v if isinstance(v, list) else [v] if v else []


def merge(old, new):
    """新的一份預報沒有的日期（例如今天早上已經過去的時段）沿用上一份。"""
    out = {}
    for k in set(old) | set(new):
        days = {d: dict(v) for d, v in old.get(k, {}).items() if d >= KEEP}
        for d, v in new.get(k, {}).items():
            days.setdefault(d, {}).update(v)
        out[k] = dict(sorted(days.items()))
    return dict(sorted(out.items()))


def wave(areas, old):
    d = json.loads(get("Model/M-B0078-001.json"))["cwaopendata"]["dataset"]
    want, new = {s[0] for a in areas.values() for s in a["spots"]}, {}
    for x in aslist(d["location"]):
        h = num(x["SignificantWaveHeight"])
        if x["LocationCode"] not in want or h is None or not 0 <= h < 25:
            continue
        m = re.search(r"\((\w+)\)", x.get("WaveDirectionForecast") or "")
        new.setdefault(x["LocationCode"], {}).setdefault(x["DateTime"][:10], {})[str(int(x["DateTime"][11:13]))] = [
            h, m.group(1).upper() if m else "", num(x.get("WavePeriod"))]
    if want - set(new):
        raise ValueError(f"少了這些地點：{sorted(want - set(new))}")
    return {"issue": d["datasetInfo"]["IssueTime"][:16], "data": merge({k: v for k, v in old.get("data", {}).items() if k in want}, new)}


def wind(areas, old):
    d = json.loads(get("Forecast/F-A0012-001.json"))["cwaopendata"]["Dataset"]
    short = {"Weather": "wx", "WindDirectionDescription": "dir", "BeaufortScaleDescription": "bf", "WaveHeightDescription": "wave"}
    want, new = {a["sea"] for a in areas.values()}, {}
    for L in aslist(d["Locations"]["Location"]):
        if L["LocationName"] in want:
            for t in (t for e in aslist(L["WeatherElement"]) for t in aslist(e["Time"])):
                new.setdefault(L["LocationName"], {}).setdefault(t["StartTime"][:10], {}).update(
                    {short[k]: v for k, v in t["ElementValue"].items() if k in short and v})
    if want - set(new) or not all(v.get("bf") for n in new.values() for v in n.values()):
        raise ValueError("海面天氣預報的內容不完整")
    return {"issue": d["DatasetInfo"]["IssueTime"][:16], "data": merge({k: v for k, v in old.get("data", {}).items() if k in want}, new)}


def obs(areas, old):
    z = zipfile.ZipFile(io.BytesIO(get("Observation/O-B0075-001.zip")))
    field = {"WaveHeight": "wave", "WavePeriod": "per", "SeaTemperature": "temp", "WindScale": "bf", "MaximumWindScale": "gust", "WindDirectionDescription": "dir"}
    limit, out = (NOW - timedelta(hours=9)).strftime("%Y-%m-%dT%H:%M"), {}
    for i in sorted({a[k][0] for a in areas.values() for k in ("temp", "buoy") if a.get(k)}):
        best = {}
        for t in ET.fromstring(z.read(i + ".xml")).iter(NS + "StationObsTime"):
            when = (t.findtext(NS + "DataTime") or "")[:16]
            for e in t.iter():
                k = field.get(e.tag.replace(NS, ""))
                v = (e.text or "").strip()
                if not k or when < limit or v in ("", "None", "-"):
                    continue
                v = v if k == "dir" else num(v)
                if v is not None and when > best.get(k, ["", ""])[1]:
                    best[k] = [v, when]
        if best.get("temp") and not 8 <= best["temp"][0] <= 36:
            del best["temp"]
        if best:
            out[i] = dict(sorted(best.items()))
    return out


def warn(areas, old):
    out = {}
    for x in aslist(json.loads(get("Warning/W-C0033-001.json"))["cwaopendata"]["dataset"]["location"]):
        if x["locationName"] in {a["county"] for a in areas.values()} and x.get("hazardConditions"):
            out[x["locationName"]] = [[h["info"]["phenomena"] + h["info"]["significance"], h["validTime"]["startTime"][:16], h["validTime"]["endTime"][:16]]
                                      for h in aslist(x["hazardConditions"]["hazards"])]
    return out


def tide(areas, old):
    """每天一次就夠（檔案 10 MB，未來一個月）。格式：日期、農曆、潮差、[滿1乾0, 當天第幾分鐘, 相對海圖公分]。"""
    d = json.loads(get("Forecast/F-A0021-001.json"))["cwaopendata"]["Resources"]["Resource"]["Data"]
    locs, out = {x["Location"]["LocationId"]: x["Location"] for x in aslist(d["TideForecasts"])}, {}
    for a in areas.values():
        days = {q[0]: q for q in old.get("data", {}).get(a["tide"], []) if q[0] >= KEEP}
        for q in aslist(locs[a["tide"]]["TimePeriods"]["Daily"]):
            y, m, dd = q["LunarDate"].split("-")
            days[q["Date"]] = [q["Date"], f"{int(m)}/{int(dd)}", q["TideRange"], [
                [1 if t["Tide"] == "滿潮" else 0, int(t["DateTime"][11:13]) * 60 + int(t["DateTime"][14:16]), int(float(t["TideHeights"]["AboveChartDatum"]))]
                for t in aslist(q["Time"])]]
        out[a["tide"]] = [days[k] for k in sorted(days)]
        if len(out[a["tide"]]) < 25 or not all(q[3] for q in out[a["tide"]]):
            raise ValueError(f"{a['name']} 的潮汐資料不完整")
    return out


def load(name):
    try:
        with open(os.path.join(ROOT, "sea", name), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save(name, data):
    with open(os.path.join(ROOT, "sea", name), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))


def main():
    with open(os.path.join(ROOT, "tools", "sea_areas.json"), encoding="utf-8") as f:
        areas = json.load(f)
    os.makedirs(os.path.join(ROOT, "sea"), exist_ok=True)
    old, new, ok = load("now.json"), {"areas": areas}, 0
    for name, fn in (("wave", wave), ("wind", wind), ("obs", obs), ("warn", warn)):
        try:
            new[name] = fn(areas, old.get(name) or {})
            ok += 1
        except Exception as e:
            new[name] = old.get(name) or {}
            print(f"::warning::{name} 沿用上一次的資料：{e!r}")
    if ok and {k: old.get(k) for k in new} != new:
        save("now.json", {"got": NOW.strftime("%Y-%m-%dT%H:%M"), **new})
        print("now.json 已更新")
    t = load("tide.json")
    if t.get("got") != TODAY or set(t.get("data", {})) != {a["tide"] for a in areas.values()}:
        try:
            save("tide.json", {"got": TODAY, "data": tide(areas, t)})
            print("tide.json 已更新")
        except Exception as e:
            print(f"::warning::潮汐沿用上一次的資料：{e!r}")
    issue = new["wave"].get("issue")
    print("浪高預報發布時間", issue)
    if not issue or NOW - datetime.fromisoformat(issue).replace(tzinfo=TW) > timedelta(hours=30):
        sys.exit("浪高預報超過 30 小時沒有更新，請檢查資料來源")


if __name__ == "__main__":
    main()
