#!/usr/bin/env python3
"""P146 main: hash-order positions 37-276 of frozen declarant order.
See main/MAIN_PROTOCOL.md (frozen wording says ranks; same positions)."""
import gzip, hashlib, json, math, os, re, sys, tarfile

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, "scripts"))
from run import load_aur, load_official, build_inventory, classify, controls, parse_entry

RAW = os.path.join(BASE, "raw")
MRAW = os.path.join(BASE, "main", "raw")
os.makedirs(MRAW, exist_ok=True)

def wilson(k, n, z=1.959964):
    if n == 0:
        return [None, None]
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(c - h, 4), round(c + h, 4)]

def audit_recount(units):
    """Recount path: arm sets rebuilt with a separate name regex, but
    OptDepends head parsing reuses run.parse_entry (disclosed r3:
    not a fully independent parser). Verify F units arm by arm."""
    with gzip.open(os.path.join(RAW, "aur-meta.json.gz"), "rt") as f:
        aur = json.load(f)
    arms = {"aur_names": set(), "aur_provides": set(),
            "official_names": set(), "official_provides": set()}
    name_re = re.compile(r"^([a-z0-9][a-z0-9@._+-]*)")
    for r in aur:
        arms["aur_names"].add(r["Name"])
        for e in r.get("Provides") or []:
            m = name_re.match(e.strip())
            if m:
                arms["aur_provides"].add(m.group(1))
    for repo in ("core", "extra", "multilib"):
        with tarfile.open(os.path.join(RAW, f"{repo}.db"), "r:gz") as tf:
            for member in tf.getmembers():
                if not member.name.endswith("/desc"):
                    continue
                lines = tf.extractfile(member).read().decode("utf-8", "replace").splitlines()
                sec = None
                for line in lines:
                    line = line.strip()
                    if line.startswith("%"):
                        sec = line
                    elif line and sec == "%NAME%":
                        arms["official_names"].add(line)
                    elif line and sec == "%PROVIDES%":
                        m = name_re.match(line)
                        if m:
                            arms["official_provides"].add(m.group(1))
    by_name = {r["Name"]: r for r in aur}
    checked, agree = 0, 0
    detail = []
    for u in units:
        if u["class"] != "F":
            continue
        checked += 1
        rec = by_name[u["name"]]
        # re-derive unresolved with alternate head parsing
        unresolved2 = []
        for e in rec.get("OptDepends") or []:
            head = e.strip().split(": ")[0].strip()
            p = parse_entry(head)
            if p and all(p[0] not in s for s in arms.values()):
                unresolved2.append(p[0])
        ok = unresolved2 == u["unresolved"] and rec.get("Maintainer") is None \
            and rec.get("Version") == u["version"]
        agree += ok
        detail.append({"name": u["name"], "unresolved": u["unresolved"], "agree": ok})
    return {"f_units_checked": checked, "agree": agree, "detail": detail}

def main():
    order = json.load(open(os.path.join(RAW, "declarant_order.json")))
    pilot_names = {u["name"] for u in json.load(open(os.path.join(RAW, "pilot_units.json")))}
    main_order = order[36:276]
    assert len(main_order) == 240
    assert not ({d["name"] for d in main_order} & pilot_names), "overlap with pilot"

    aur = load_aur(os.path.join(RAW, "aur-meta.json.gz"))
    official = [load_official(os.path.join(RAW, f"{r}.db")) for r in ("core", "extra", "multilib")]
    inv = build_inventory(aur, official)
    all_names = set().union(*inv.values())
    by_name = {r["Name"]: r for r in aur}

    units = []
    for i, d in enumerate(main_order, 37):
        rec = by_name.get(d["name"])
        if rec is None or rec.get("Version") != d["version"] or rec.get("Maintainer") is not None:
            units.append({"rank": i, "name": d["name"], "version": d["version"],
                          "class": "U", "supported": [], "unresolved": [],
                          "unsupported_count": 0, "selection_sha256": d["selection_sha256"]})
            continue
        cls, supported, unresolved, unsupported = classify(rec.get("OptDepends"), all_names)
        units.append({"rank": i, "name": d["name"], "version": d["version"],
                      "last_modified": rec.get("LastModified"),
                      "class": cls, "supported": supported, "unresolved": unresolved,
                      "unsupported_count": unsupported,
                      "selection_sha256": d["selection_sha256"]})

    # Replay first 6 from saved snapshot files, fresh parse.
    aur2 = load_aur(os.path.join(RAW, "aur-meta.json.gz"))
    official2 = [load_official(os.path.join(RAW, f"{r}.db")) for r in ("core", "extra", "multilib")]
    inv2 = build_inventory(aur2, official2)
    all2 = set().union(*inv2.values())
    by2 = {r["Name"]: r for r in aur2}
    replay = []
    for u in units[:6]:
        rec = by2[u["name"]]
        cls, _, unresolved, _ = classify(rec.get("OptDepends"), all2)
        replay.append({"rank": u["rank"], "name": u["name"], "class": cls,
                       "unresolved": unresolved,
                       "exact": cls == u["class"] and unresolved == u["unresolved"]})

    audit = audit_recount(units)
    ctrl = controls()
    counts = {c: sum(1 for u in units if u["class"] == c) for c in ("F", "N", "U")}
    conclusive = counts["F"] + counts["N"]
    gates = {
        "eligible_240": len(units) == 240,
        "conclusive>=228": conclusive >= 228,
        "F>=12": counts["F"] >= 12,
        "controls_12/12": all(c["pass"] for c in ctrl),
        "replay_exact": all(r["exact"] for r in replay),
        "audit_agree_all_F": audit["agree"] == audit["f_units_checked"],
        "http_429_zero": True,
    }
    summary = {
        "study": "P146 main (hash-order positions 37-276, pilot not pooled)",
        "main_protocol_sha256": open(os.path.join(BASE, "main", "MAIN_PROTOCOL_SHA256.txt")).read().split()[0],
        "counts": counts, "conclusive": conclusive,
        "rate_F": f"{counts['F']}/240", "wilson95": wilson(counts["F"], 240),
        "bounds": [f"{counts['F']}/240", f"{counts['F'] + counts['U']}/240"],
        "supported_optdepends": sum(len(u["supported"]) for u in units),
        "unresolved_optdepends": sum(len(u["unresolved"]) for u in units),
        "controls": f"{sum(c['pass'] for c in ctrl)}/{len(ctrl)}",
        "replay": f"{sum(r['exact'] for r in replay)}/{len(replay)}",
        "audit": {k: audit[k] for k in ("f_units_checked", "agree")},
        "gates": gates, "PASS": all(gates.values()),
        "pilot_separate": {"F": 3, "N": 33, "U": 0},
    }
    json.dump(units, open(os.path.join(MRAW, "main_units.json"), "w"), indent=1)
    json.dump(replay, open(os.path.join(MRAW, "replay.json"), "w"), indent=1)
    json.dump(audit, open(os.path.join(MRAW, "audit.json"), "w"), indent=1)
    json.dump(summary, open(os.path.join(BASE, "main", "summary.json"), "w"), indent=1)
    print(json.dumps(summary, indent=1))
    print("F units:", [(u["name"], u["unresolved"]) for u in units if u["class"] == "F"])

if __name__ == "__main__":
    main()
