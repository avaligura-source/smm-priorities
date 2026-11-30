"""Build data.json for the SMM priorities page from Airtable record dumps.

Usage: python3 tools/build.py <records_page1.json> [<records_page2.json> ...]
Each input is the JSON returned by the Airtable MCP list_records_for_table call on
Creative Hub / Concepts with fields: Created (fldgyyYhb0trhZnR6), Priority
(fldXtIp7UIyooqDov), CMM 4Letters (fldwrhBHRiOAQXAsY), Deadline (fldEDua7n8Cr8WhSP),
Designer 4Letters (fldyKWItAWXQWMNpR).
Only tasks whose Designer is a motion designer (is_motion in tools/people.json, from the
"Motion Designer?" checkbox in Team) are counted.
Codes missing from tools/people.json are printed as UNKNOWN and skipped.
"""
import json, sys, os, datetime as dt
from zoneinfo import ZoneInfo

K = ZoneInfo("Europe/Kyiv")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
people = json.load(open(os.path.join(ROOT, "tools", "people.json")))
PRI = {"P0", "P1", "P2", "Blocker"}

def linked(v):
    return [x for vs in v["valuesByLinkedRecordId"].values() for x in vs] if v else []

recs = [r for f in sys.argv[1:] for r in json.load(open(f))["records"]]
items = []
for r in recs:
    c = r["cellValuesByFieldId"]
    t = dt.datetime.fromisoformat(c["fldgyyYhb0trhZnR6"].replace("Z", "+00:00")).astimezone(K)
    code = (linked(c.get("fldwrhBHRiOAQXAsY")) or ["—"])[0]
    pr = (c.get("fldXtIp7UIyooqDov") or {}).get("name")
    des = linked(c.get("fldyKWItAWXQWMNpR"))
    items.append((t, code, pr, c.get("fldEDua7n8Cr8WhSP"), des))
if not items:
    sys.exit("no records")
first = min(i[0] for i in items).date()
unknown = set()
weeks = {}
for t, code, pr, dl, des in items:
    monday = t.date() - dt.timedelta(days=t.weekday())
    if monday < first or pr not in PRI:
        continue
    p = people.get(code)
    if p is None:
        unknown.add(code); continue
    if not p["is_cmm"]:
        continue
    unknown.update(d for d in des if d not in people)
    if not any(people.get(d, {}).get("is_motion") for d in des):
        continue
    cell = (weeks.setdefault(monday.isoformat(), {}).setdefault(p["name"], {})
            .setdefault(str(t.isoweekday()), {}).setdefault(pr, {"n": 0, "dl": {}}))
    cell["n"] += 1
    k = dl or "none"
    cell["dl"][k] = cell["dl"].get(k, 0) + 1
out = {"updated": dt.datetime.now(K).strftime("%d.%m.%Y %H:%M"), "weeks": weeks}
json.dump(out, open(os.path.join(ROOT, "data.json"), "w"), ensure_ascii=False, separators=(",", ":"))
print("records", len(items), "weeks", sorted(weeks))
if unknown:
    print("UNKNOWN", sorted(unknown))
