#!/usr/bin/env python3
"""P146 r2 audit: reconcile 1885 vs 1936, groups/provider universe,
negative-unit recount, freeze provenance. Read-only on frozen snapshot."""
import gzip, hashlib, json, os, re, tarfile, glob, collections

STUDY = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "study")
RAW = os.path.join(STUDY, "raw")
ENTRY = re.compile(r"^([a-z0-9][a-z0-9@._+-]*)(?:(>=|<=|=|>|<)([^:\s]+))?$")
LOOSE = re.compile(r"^([A-Za-z0-9][A-Za-z0-9@._+-]*)(?:(>=|<=|=|>|<)(.+))?$")

def parse(e, rx=ENTRY):
    if not isinstance(e, str): return None
    m = rx.match(e.strip().split(": ", 1)[0].strip())
    return m.group(1) if m else None

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""): h.update(c)
    return h.hexdigest()

aur = json.load(gzip.open(os.path.join(RAW, "aur-meta.json.gz"), "rt"))
# official arms incl. groups, loose provides
off_names, off_prov_strict, off_prov_loose, off_groups = set(), set(), set(), set()
for repo in ("core", "extra", "multilib"):
    with tarfile.open(os.path.join(RAW, f"{repo}.db"), "r:gz") as tf:
        for mem in tf.getmembers():
            if not mem.name.endswith("/desc"): continue
            sec = None
            for line in tf.extractfile(mem).read().decode("utf8", "replace").splitlines():
                line = line.strip()
                if line.startswith("%") and line.endswith("%"): sec = line; continue
                if not line: continue
                if sec == "%NAME%": off_names.add(line)
                elif sec == "%GROUPS%": off_groups.add(line)
                elif sec == "%PROVIDES%":
                    if parse(line): off_prov_strict.add(parse(line))
                    if parse(line, LOOSE): off_prov_loose.add(parse(line, LOOSE))
aur_names = {r["Name"] for r in aur if r.get("Name")}
aur_bases = {r["PackageBase"] for r in aur if r.get("PackageBase")}
aur_groups = {g for r in aur for g in (r.get("Groups") or [])}
aur_prov_strict, aur_prov_loose = set(), set()
for r in aur:
    for e in r.get("Provides") or []:
        if parse(e): aur_prov_strict.add(parse(e))
        if parse(e, LOOSE): aur_prov_loose.add(parse(e, LOOSE))
strict = aur_names | aur_prov_strict | off_names | off_prov_strict

def classify(rec, universe):
    sup = [parse(e) for e in rec.get("OptDepends") or []]
    sup = [s for s in sup if s]
    if not sup: return "NOT_DECLARANT", sup, []
    un = [s for s in sup if s not in universe]
    return ("F" if un else "N"), sup, un

# prior exclusions exactly as pilot script
excluded = set()
pats = [os.path.expanduser(f"~/workspace/p{n}-silent-contract/raw/units/*.json") for n in (129,130,131,132)]
pats.append(os.path.expanduser("~/workspace/p132-silent-contract/main/raw/units/*.json"))
for pat in pats:
    for fp in glob.glob(pat):
        try: excluded.add(json.load(open(fp))["pin"]["Name"])
        except Exception: pass

orphans = [r for r in aur if r.get("Maintainer") is None]
decl_all = [(r,)+classify(r, strict) for r in orphans]
decl_all = [x for x in decl_all if x[1] != "NOT_DECLARANT"]
decl_excl = [x for x in decl_all if x[0]["Name"] in excluded]
decl_study = [x for x in decl_all if x[0]["Name"] not in excluded]
cnt = lambda xs: collections.Counter(x[1] for x in xs)

# expanded universes: would any F flip?
universes = {
 "strict (study)": strict,
 "+official groups": strict | off_groups,
 "+AUR groups": strict | aur_groups,
 "+all groups": strict | off_groups | aur_groups,
 "+loose provides (case/epoch/.so)": aur_names | aur_prov_loose | off_names | off_prov_loose,
 "+PackageBase names": strict | aur_bases,
 "+everything": aur_names | aur_bases | aur_prov_loose | off_names | off_prov_loose | off_groups | aur_groups,
}
pilot = json.load(open(os.path.join(RAW, "pilot_units.json")))
main = json.load(open(os.path.join(STUDY, "main/raw/main_units.json")))
by_name = {r["Name"]: r for r in aur}
flip = {}
for label, uni in universes.items():
    flips = []
    for u in pilot + main:
        cls, _, un = classify(by_name[u["name"]], uni)
        if cls != u["class"]: flips.append({"name": u["name"], "was": u["class"], "now": cls, "unresolved": un})
    flip[label] = flips
unresolved_main = sorted({n for u in main for n in u["unresolved"]})
unresolved_pilot = sorted({n for u in pilot for n in u["unresolved"]})
unresolved_all = sorted(set(unresolved_pilot) | set(unresolved_main))  # union: python-pymic in both
# PackageBase clustering (r3)
def base_stats(units):
    bases=[by_name[u["name"]].get("PackageBase") or u["name"] for u in units]
    fb={b for b,u in zip(bases,units) if u["class"]=="F"}
    import collections as _c
    return {"units":len(units),"distinct_package_bases":len(set(bases)),"f_units":sum(u["class"]=="F" for u in units),"distinct_f_package_bases":len(fb),"package_base_f_rate":f"{len(fb)}/{len(set(bases))}","duplicate_bases":sorted(b for b,c in _c.Counter(bases).items() if c>1)}
package_base={"pilot":base_stats(pilot),"main":base_stats(main),"pilot_plus_main":base_stats(pilot+main)}

# negative recount: ALL N units, independent loose reparse of raw entries
neg = [u for u in pilot + main if u["class"] == "N"]
neg_bad, neg_entries = [], 0
for u in neg:
    rec = by_name[u["name"]]
    assert rec.get("Maintainer") is None and rec.get("Version") == u["version"]
    for e in rec.get("OptDepends") or []:
        n = parse(e)
        if n is None: continue
        neg_entries += 1
        arms = [n in aur_names, n in aur_prov_strict, n in off_names, n in off_prov_strict]
        if not any(arms): neg_bad.append({"unit": u["name"], "entry": e, "name": n})
# deterministic negative sample: every 8th N in hash-order position
neg_sorted = sorted(neg, key=lambda u: u.get("rank", u.get("slot", 0)))  # hash-order position
sample = [{"name": u["name"], "version": u["version"],
           "optdepends": [s["name"] for s in u["supported"]]} for u in neg_sorted[::8][:30]]

# unsupported entries among study declarants / sampled units
unsup = []
for r, cls, sup, un in decl_study:
    for e in r.get("OptDepends") or []:
        if parse(e) is None: unsup.append({"unit": r["Name"], "entry": e, "loose_name": parse(e, LOOSE),
                                          "loose_resolves": parse(e, LOOSE) in (aur_names|aur_prov_loose|off_names|off_prov_loose)})
sampled_names = {u["name"] for u in pilot+main}
unsup_sampled = [x for x in unsup if x["unit"] in sampled_names]
# all unsupported entries in non-excluded orphan records (summary.json counted 5)
unsup_all = []
for r in orphans:
    if r["Name"] in excluded: continue
    for e in r.get("OptDepends") or []:
        if parse(e) is None:
            unsup_all.append({"unit": r["Name"], "entry": e, "loose_name": parse(e, LOOSE),
                              "is_declarant": classify(r, strict)[0] != "NOT_DECLARANT"})

prov = {}
for fn in ["aur-meta.json.gz", "core.db", "extra.db", "multilib.db"]:
    p = os.path.join(RAW, fn); prov[fn] = {"sha256": sha(p), "bytes": os.path.getsize(p)}
for rel in ["PILOT_PROTOCOL.md", "NOVELTY.md", "main/MAIN_PROTOCOL.md"]:
    p = os.path.join(STUDY, rel); prov[rel] = {"sha256": sha(p), "bytes": os.path.getsize(p)}

out = {
 "reconcile": {
   "orphan_records": len(orphans),
   "orphan_declarants_all": len(decl_all), "counts_all": dict(cnt(decl_all)),
   "excluded_prior_names_total": len(excluded),
   "excluded_that_are_orphan_declarants": len(decl_excl), "counts_excluded": dict(cnt(decl_excl)),
   "study_declarants": len(decl_study), "counts_study_frame": dict(cnt(decl_study)),
   "identity": f"{len(decl_study)} + {len(decl_excl)} = {len(decl_all)}",
   "census_rate_all": f"{cnt(decl_all)['F']}/{len(decl_all)}",
   "frame_rate_study": f"{cnt(decl_study)['F']}/{len(decl_study)}",
   "excluded_rate": f"{cnt(decl_excl)['F']}/{len(decl_excl)}",
 },
 "universe_sizes": {"aur_names": len(aur_names), "aur_provides_strict": len(aur_prov_strict),
   "aur_provides_loose": len(aur_prov_loose), "official_names": len(off_names),
   "official_provides_strict": len(off_prov_strict), "official_provides_loose": len(off_prov_loose),
   "official_groups": len(off_groups), "aur_groups": len(aur_groups), "aur_package_bases": len(aur_bases)},
 "unresolved_names_pilot": unresolved_pilot, "unresolved_names_main": unresolved_main,
 "unresolved_names_all_distinct": unresolved_all, "unresolved_names_all_count": len(unresolved_all),
 "package_base_clustering": package_base,
 "loose_provides_dropped_by_strict_entry_re": {"aur": len(aur_prov_loose)-len(aur_prov_strict), "official": len(off_prov_loose)-len(off_prov_strict), "total": (len(aur_prov_loose)-len(aur_prov_strict))+(len(off_prov_loose)-len(off_prov_strict))},
 "unresolved_in_official_groups": [n for n in unresolved_pilot+unresolved_main if n in off_groups],
 "unresolved_in_aur_groups": [n for n in unresolved_pilot+unresolved_main if n in aur_groups],
 "unresolved_in_loose_provides": [n for n in unresolved_pilot+unresolved_main if n in aur_prov_loose|off_prov_loose],
 "unresolved_in_package_bases": [n for n in unresolved_pilot+unresolved_main if n in aur_bases],
 "class_flips_by_expanded_universe": {k: v for k, v in flip.items()},
 "negative_audit": {"n_units_recounted": len(neg), "supported_entries_rechecked": neg_entries,
   "entries_failing_all_arms": neg_bad, "sample_every_8th": sample},
 "unsupported_in_study_declarants": unsup,
 "unsupported_in_sampled_units": unsup_sampled,
 "unsupported_all_nonexcluded_orphans": unsup_all,
 "provenance": prov,
}
print(json.dumps(out, indent=1))
with open(os.path.join(os.path.dirname(__file__), "..", "AUDIT_R2.json"), "w") as f:
    json.dump(out, f, indent=1)
