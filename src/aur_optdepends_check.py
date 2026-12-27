#!/usr/bin/env python3
"""Check whether AUR optdepends names resolve in a supplied snapshot.

Supplied inputs only (no network): the AUR extended metadata gzip
(packages-meta-ext-v1.json.gz) and official core/extra/multilib .db
files. A name resolves if it is an AUR package name, an AUR provides
name, an official package name, or an official provides name.
Version constraints on optdepends are parsed but not assessed
(presence estimand). Missing or corrupt inputs fail closed.

Limitation (disclosed r3): the strict ENTRY_RE silently drops
provides entries it cannot parse -- uppercase virtuals, epoch
versions, .so sonames. On the 2026-12-27 study snapshot that is
603 provides names (506 AUR + 97 official) absent from the strict
inventory; expanding to loose provides flipped 0/276 sampled study
units, but on other snapshots a strict-only run can over-report F.
Pass --loose-provides to include loosely parsed provides names.
Exit codes: 0 for both F and N results, 2 only for input errors
(missing/corrupt snapshot, package not found, bad arguments).
%REPLACES% is not treated as a provider.
"""
import argparse, gzip, json, re, sys, tarfile

ENTRY_RE = re.compile(r"^([a-z0-9][a-z0-9@._+-]*)(?:(>=|<=|=|>|<)([^:\s]+))?$")
LOOSE_RE = re.compile(r"^([A-Za-z0-9][A-Za-z0-9@._+-]*)(?:(>=|<=|=|>|<)(.+))?$")

class InputError(Exception):
    pass

def parse_entry(entry, loose=False):
    if not isinstance(entry, str):
        return None
    head = entry.strip().split(": ", 1)[0].strip()
    m = (LOOSE_RE if loose else ENTRY_RE).match(head)
    return (m.group(1), m.group(2), m.group(3)) if m else None

def load_aur(path):
    try:
        with gzip.open(path, "rt", encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:
        raise InputError(f"cannot read AUR metadata {path}: {e}")
    if not isinstance(data, list) or not data:
        raise InputError(f"AUR metadata {path} is not a non-empty list")
    return data

def load_official(path, loose=False):
    names, provides = set(), set()
    try:
        with tarfile.open(path, "r:gz") as tf:
            for member in tf.getmembers():
                if not member.name.endswith("/desc"):
                    continue
                text = tf.extractfile(member).read().decode("utf-8", "replace")
                section = None
                for line in text.splitlines():
                    line = line.strip()
                    if line.startswith("%") and line.endswith("%"):
                        section = line
                    elif line and section == "%NAME%":
                        names.add(line)
                    elif line and section == "%PROVIDES%":
                        p = parse_entry(line, loose=loose)
                        if p:
                            provides.add(p[0])
    except InputError:
        raise
    except Exception as e:
        raise InputError(f"cannot read official db {path}: {e}")
    if not names:
        raise InputError(f"official db {path} contained no packages")
    return names, provides

def build_inventory(aur, official_dbs, loose=False):
    inv = {"aur_names": set(), "aur_provides": set(),
           "official_names": set(), "official_provides": set()}
    for r in aur:
        if r.get("Name"):
            inv["aur_names"].add(r["Name"])
        for e in r.get("Provides") or []:
            p = parse_entry(e, loose=loose)
            if p:
                inv["aur_provides"].add(p[0])
    for names, provides in official_dbs:
        inv["official_names"] |= names
        inv["official_provides"] |= provides
    return inv

def check_record(record, all_names):
    supported, unresolved, unsupported = [], [], 0
    for e in record.get("OptDepends") or []:
        p = parse_entry(e)
        if p is None:
            unsupported += 1
            continue
        supported.append({"entry": e, "name": p[0], "operator": p[1], "version": p[2]})
        if p[0] not in all_names:
            unresolved.append(p[0])
    cls = "NOT_DECLARANT" if not supported else ("F" if unresolved else "N")
    return {"name": record.get("Name"), "version": record.get("Version"),
            "maintainer": record.get("Maintainer"), "class": cls,
            "supported": supported, "unresolved": unresolved,
            "unsupported_count": unsupported}

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--aur-meta", required=True, help="packages-meta-ext-v1.json.gz")
    ap.add_argument("--official-db", action="append", required=True,
                    help="official repo .db file (repeat for core/extra/multilib)")
    ap.add_argument("--package", help="check a single AUR package by name")
    ap.add_argument("--orphans", action="store_true",
                    help="aggregate over orphaned optdepends declarants")
    ap.add_argument("--loose-provides", action="store_true",
                    help="include loosely parsed provides (uppercase/epoch/.so)")
    ap.add_argument("--timeout", type=float, default=30.0,
                    help="reserved; supplied-file mode performs no network I/O")
    args = ap.parse_args(argv)
    if bool(args.package) == bool(args.orphans):
        ap.error("give exactly one of --package or --orphans")
    try:
        aur = load_aur(args.aur_meta)
        official = [load_official(p, loose=args.loose_provides) for p in args.official_db]
    except InputError as e:
        print(json.dumps({"error": str(e)}))
        return 2
    inv = build_inventory(aur, official, loose=args.loose_provides)
    all_names = set().union(*inv.values())
    if args.package:
        rec = next((r for r in aur if r.get("Name") == args.package), None)
        if rec is None:
            print(json.dumps({"error": f"package not in snapshot: {args.package}"}))
            return 2
        print(json.dumps(check_record(rec, all_names), indent=1))
        return 0
    counts = {"F": 0, "N": 0}
    f_units = []
    for r in aur:
        if r.get("Maintainer") is not None:
            continue
        res = check_record(r, all_names)
        if res["class"] == "NOT_DECLARANT":
            continue
        counts[res["class"]] += 1
        if res["class"] == "F":
            f_units.append({"name": res["name"], "unresolved": res["unresolved"]})
    total = counts["F"] + counts["N"]
    print(json.dumps({"orphan_declarants": total, "counts": counts,
                      "rate_F": f"{counts['F']}/{total}" if total else None,
                      "f_units": f_units}, indent=1))
    return 0

if __name__ == "__main__":
    sys.exit(main())
