"""Fetch full metadata for every cited DOI (Crossref; DataCite for PhysioNet datasets) -> refs/meta.json"""
import json, sys, time, urllib.request
sys.stdout.reconfigure(encoding="utf-8")
KEYS = {
 "fincke": "10.1016/j.jacc.2004.03.060", "korabathina": "10.1002/ccd.23309", "kang": "10.1016/j.healun.2015.06.009",
 "kochav": "10.1016/j.cardfail.2018.03.008", "attia": "10.1038/s41591-018-0240-2", "schlesinger": "10.1016/j.jacadv.2022.100003",
 "raghu": "10.1038/s41598-023-30900-9", "wang": "10.1016/j.amjcard.2025.09.037", "saugel": "10.1016/j.bja.2020.09.049",
 "critchley1999": "10.1023/a:1009982611386", "critchley2010": "10.1213/ane.0b013e3181f08a5b", "brody": "10.1161/01.res.4.6.731",
 "hilmi": "10.1002/lt.21381", "saeb": "10.1093/gigascience/gix019", "roberts": "10.1111/ecog.02881",
 "kaufman": "10.1145/2382577.2382579", "kapoor": "10.1016/j.patter.2023.100804", "parker": "10.1186/1471-2105-8-326",
 "airola": "10.1016/j.csda.2010.11.018", "varma": "10.1186/1471-2105-7-91", "lakens": "10.1177/1948550617697177",
 "tripodai": "10.1136/bmj-2023-078378", "riley": "10.1136/bmj.m441", "goldberger": "10.1161/01.cir.101.23.e215",
 "vitaldb": "10.1038/s41597-022-01411-5", "mimic3": "10.1038/sdata.2016.35",
 "scgrhc": "10.13026/133d-pk11", "mimic3wdb": "10.13026/c2294b",
}
get = lambda u: json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "ref-check/1.0"}), timeout=30))
M = {}
for k, d in KEYS.items():
    try:
        if d.startswith("10.13026"):
            a = get("https://api.datacite.org/dois/" + d)["data"]["attributes"]
            M[k] = dict(src="datacite", DOI=d, title=a["titles"][0]["title"], year=a["publicationYear"], publisher=a["publisher"] if isinstance(a["publisher"], str) else a["publisher"].get("name"),
                        version=a.get("version"), authors=[(c.get("familyName", c["name"]), c.get("givenName", "")) for c in a["creators"]])
        else:
            m = get("https://api.crossref.org/works/" + d)["message"]
            M[k] = dict(src="crossref", DOI=m["DOI"], title=m["title"][0], year=(m.get("published-print") or m.get("published-online") or m["issued"])["date-parts"][0][0],
                        journal=(m.get("short-container-title") or m.get("container-title") or [""])[0], volume=m.get("volume"), issue=m.get("issue"),
                        page=m.get("page") or m.get("article-number"), authors=[(a.get("family", a.get("name")), a.get("given", "")) for a in m.get("author", [])])
        print(k, M[k]["year"], M[k]["title"][:80], "|", M[k].get("journal") or M[k].get("publisher"), M[k].get("volume"), M[k].get("page"), len(M[k]["authors"]))
    except Exception as e:
        print(k, "ERR", e)
    time.sleep(1.5)
json.dump(M, open("refs/meta.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
