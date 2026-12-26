# -*- coding: utf-8 -*-
"""参考文献核实：用 Crossref 按题名检索，保存原始返回，输出作者/题名/年/卷期/页码供逐条比对。
用法：python verify_refs.py <输出目录>"""
import json
import os
import sys
import time
import urllib.parse
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
OUT = sys.argv[1] if len(sys.argv) > 1 else "."
os.makedirs(OUT, exist_ok=True)
UA = {"User-Agent": "refcheck/1.0 (course paper reference check)"}

Q = [
    ("Campion1996", "Structural properties and classification of kinematic and dynamic models of wheeled mobile robots"),
    ("Siegwart2011", "Introduction to Autonomous Mobile Robots Siegwart Nourbakhsh Scaramuzza"),
    ("Connette2008", "Control of an pseudo-omnidirectional, non-holonomic, mobile robot based on an ICM representation in spherical coordinates"),
    ("Kanayama1990", "A stable tracking control method for an autonomous mobile robot"),
    ("Falcone2007", "Predictive Active Steering Control for Autonomous Vehicle Systems"),
    ("Rawlings2017", "Model Predictive Control: Theory, Computation, and Design Rawlings Mayne Diehl"),
    ("Han2009", "From PID to Active Disturbance Rejection Control"),
    ("Gao2003", "Scaling and bandwidth-parameterization based controller tuning"),
    ("Rajamani2012", "Vehicle Dynamics and Control Rajamani"),
    ("Skogestad2003", "Simple analytic rules for model reduction and PID controller tuning"),
]


def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.loads(r.read().decode("utf-8"))


def brief(it):
    au = ["%s %s" % (a.get("family", ""), a.get("given", "")) for a in it.get("author", [])]
    yr = (it.get("published-print") or it.get("published-online") or it.get("issued") or {}).get("date-parts", [[None]])[0][0]
    return dict(doi=it.get("DOI"), type=it.get("type"), title=(it.get("title") or [""])[0],
                container=(it.get("container-title") or [""])[0], authors=au, year=yr,
                volume=it.get("volume"), issue=it.get("issue"), page=it.get("page"),
                publisher=it.get("publisher"), isbn=it.get("ISBN"))


res = {}
keys = sys.argv[2:] or [k for k, _ in Q]
for key, q in Q:
    if key not in keys:
        continue
    url = "https://api.crossref.org/works?rows=3&query.bibliographic=" + urllib.parse.quote(q)
    try:
        js = get(url)
        items = js["message"]["items"]
        res[key] = {"query": q, "items": [brief(i) for i in items]}
        json.dump(js, open(os.path.join(OUT, "crossref_%s.json" % key), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    except Exception as e:  # noqa: BLE001
        res[key] = {"query": q, "error": str(e)}
    print("==", key)
    for it in res[key].get("items", [])[:2]:
        print("  ", json.dumps(it, ensure_ascii=False))
    time.sleep(1)
json.dump(res, open(os.path.join(OUT, "crossref_summary.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
