"""ดึงยอดคัดกรองจาก CheckPD (API สาธารณะที่หน้า checkpd.org ใช้) แล้วบันทึกเป็น data/latest.json
และต่อประวัติรายวันใน data/history.json  — รันโดย GitHub Actions ทุกวัน"""
import json, os, urllib.parse, urllib.request, datetime

API = "https://pd-stats-backend-805525965561.asia-southeast1.run.app/api/public/dashboard-stats"
PROVINCE, AREA = "อุทัยธานี", "บ้านไร่"
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")

def get(**q):
    url = API + "?" + urllib.parse.urlencode(q)
    req = urllib.request.Request(url, headers={"User-Agent": "banrai-pd-dashboard"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)

def slim(d):
    keep = ["name", "count", "risk", "normal", "pending", "no_test", "complete", "partial"]
    return [{k: c.get(k, 0) for k in keep} for c in d.get("child_breakdown", [])]

prov, area = get(province=PROVINCE), get(province=PROVINCE, area=AREA)
if not prov.get("child_breakdown") or not area.get("child_breakdown"):
    raise SystemExit("CheckPD ส่งข้อมูลว่างกลับมา ไม่บันทึกทับ")

latest = {
    "fetched_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
    "source_generated_at": area.get("generated_at"),
    "districts": slim(prov),
    "tambons": slim(area),
}
with open(os.path.join(HERE, "latest.json"), "w", encoding="utf-8") as f:
    json.dump(latest, f, ensure_ascii=False, indent=1)

hp = os.path.join(HERE, "history.json")
hist = json.load(open(hp, encoding="utf-8")) if os.path.exists(hp) else []
today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=7))).date().isoformat()
hist = [h for h in hist if h["date"] != today]
hist.append({"date": today,
             "districts": {c["name"]: c["count"] for c in latest["districts"]},
             "tambons": {c["name"]: c["count"] for c in latest["tambons"]}})
with open(hp, "w", encoding="utf-8") as f:
    json.dump(hist, f, ensure_ascii=False, indent=1)
print("ok", today, sum(c["count"] for c in latest["tambons"]))
