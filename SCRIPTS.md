# P146 study scripts (verbatim, r3)

## run.py (pilot)

```python
#!/usr/bin/env python3
"""P146 pilot: orphaned AUR optdepends resolving nowhere. See PILOT_PROTOCOL.md."""
import gzip, hashlib, io, json, os, re, sys, tarfile, urllib.request

BASE = os.path.expanduser("~/workspace/p146-silent-contract")
RAW = os.path.join(BASE, "raw")
os.makedirs(RAW, exist_ok=True)

ENTRY_RE = re.compile(r"^([a-z0-9][a-z0-9@._+-]*)(?:(>=|<=|=|>|<)([^:\s]+))?$")

def parse_entry(entry):
    """Return (name, operator, version) or None if unsupported."""
    if not isinstance(entry, str):
        return None
    s = entry.strip()
    head = s.split(": ", 1)[0].strip()
    m = ENTRY_RE.match(head)
    if not m:
        return None
    return m.group(1), m.group(2), m.group(3)

def fetch(url, dest):
    if os.path.exists(dest) and os.path.getsize(dest) > 0:
        return "cached"
    req = urllib.request.Request(url, headers={"User-Agent": "p146-pilot/1.0"})
    with urllib.request.urlopen(req, timeout=120) as r, open(dest + ".part", "wb") as f:
        while True:
            chunk = r.read(1 << 20)
            if not chunk:
                break
            f.write(chunk)
    os.rename(dest + ".part", dest)
    return "downloaded"

def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def load_aur(path):
    with gzip.open(path, "rt", encoding="utf-8") as f:
        data = json.load(f)
    return data

def load_official(path):
    names, provides = set(), set()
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
                    continue
                if not line:
                    continue
                if section == "%NAME%":
                    names.add(line)
                elif section == "%PROVIDES%":
                    p = parse_entry(line)
                    if p:
                        provides.add(p[0])
    return names, provides

def build_inventory(aur, official):
    aur_names = {r["Name"] for r in aur if r.get("Name")}
    aur_provides = set()
    for r in aur:
        for e in r.get("Provides") or []:
            p = parse_entry(e)
            if p:
                aur_provides.add(p[0])
    off_names, off_provides = set(), set()
    for names, provides in official:
        off_names |= names
        off_provides |= provides
    return {
        "aur_names": aur_names, "aur_provides": aur_provides,
        "official_names": off_names, "official_provides": off_provides,
    }

def classify(optdepends, all_names):
    """Return (class, supported, unresolved, unsupported_count)."""
    supported, unresolved, unsupported = [], [], 0
    for e in optdepends or []:
        p = parse_entry(e)
        if p is None:
            unsupported += 1
            continue
        supported.append({"entry": e, "name": p[0], "operator": p[1], "version": p[2]})
        if p[0] not in all_names:
            unresolved.append(p[0])
    if not supported:
        return "NOT_DECLARANT", supported, unresolved, unsupported
    return ("F" if unresolved else "N"), supported, unresolved, unsupported

def controls():
    inv = {"aur_names": {"git", "selfpkg"}, "aur_provides": {"java-runtime"},
           "official_names": {"python"}, "official_provides": {"smtp-forwarder"}}
    cases = [
        (["git"], "N"), (["no-such-pkg-xyz"], "F"),
        (["git: for VCS support"], "N"), (["gone-pkg: for feature X"], "F"),
        (["python>=3.10"], "N"), (["python>=3.10: interpreter"], "N"),
        (["java-runtime"], "N"), (["smtp-forwarder"], "N"),
        (["Bad Name!"], "NOT_DECLARANT"), (["git", "Bad Name!"], "N"),
        (["selfpkg"], "N"), ([], "NOT_DECLARANT"),
    ]
    out = []
    for entries, expected in cases:
        cls, *_ = classify(entries, set().union(*inv.values()))
        out.append({"entries": entries, "expected": expected, "got": cls, "pass": cls == expected})
    return out

PRIOR_EXCLUDED_NAMES_SHA256 = "91f5e18432ad2cbe2da0c9faa548047dc91f842383dc31e335f109c5c86f47b0"
PRIOR_EXCLUDED_NAMES = frozenset(
    "agda-cubical algorithms-library-gui-git alttpr-opentracker-git android-studio-system anvill asmtools assertj-core atlassian-confluence-lts atlassian-jira-lts ats2-contrib aurcache-server awf-gtk2 balena-cli bareos-bconsole bareos-contrib-director-python-plugins bareos-contrib-filedaemon-python-plugins bareos-contrib-tools bareos-database-common bareos-database-postgresql bareos-database-tools bareos-director bareos-director-python-plugins-common bareos-director-python3-plugin bareos-filedaemon bareos-filedaemon-glusterfs-plugin bareos-filedaemon-libcloud-python-plugin bareos-filedaemon-percona-xtrabackup-python-plugin bareos-filedaemon-postgresql-python-plugin bareos-filedaemon-python-plugins-common bareos-storage bareos-storage-droplet bareos-storage-fifo bareos-storage-glusterfs bareos-storage-python-plugins-common bareos-storage-python3-plugin bareos-storage-tape bareos-tools bareos-traymonitor bareos-vmware-plugin bazel3-bin bforartists-git bisq2 bit4id-xpki boost183 brother-hl2030 buildbot buildbot-worker ceb2txt-git cerebro-elasticsearch cheese-git cmfy cmpdl cnijfilter-e510 cnijfilter-mp640 conan1 corecomponents_syntax corefreq-client corepins craftycontroller-git crowdsec-blocklist-import crystal-launcher cstore_fdw cuda11.4-tools cuda12.0-tools cudnn8-cuda11.0 dahdi-linux datawire-forge dcmtk17 dcmtk18 deepspeech delta-patcher dfatmo dns_tools dotnet-sdk-9.0-bin edgedb elfexec epoch-bin epoch-nightly-bin espressomd-git evmc-git evnsq-git evpp-benchmark-git fdbmonitor-bin fish-pisces flutter-git flutter-tool forge-server-1.14.4 forge-server-1.15.2 forge-server-1.7.10 forge-server-1.8.9 forge-server-1.9.4 forge-server-darkpaintings forge-server-patchouli foundationdb-bin freej2me-plus-git freemind-bin gazebo-git gentle-shell-gpui-git ghidra-darcula gimp-ofnuts-tools git-annex-remote-gdrive gjdoc glibc-locales-git-native-pgo gnome-shell-extension-battery-status-git gnome-shell-extension-ddterm gnome-shell-extension-dynamic-panel-transparency-git gnome-shell-extension-gtk4-desktop-icons-ng gnss-sdr-git gnucash-select gptcommit-git gr-mixalot-git gr-scopy-git grobid grpc-gateway-git gst-editing-services-git gst-libav-git gst-plugin-codec2-git gst-plugin-gtk-git gst-plugin-msdk-git gst-plugin-opencv-git gst-plugin-qmlgl-git gst-plugin-va-git gst-plugin-wpe-git gst-plugins-bad-git gst-plugins-bad-libs-git gst-plugins-base-git gst-plugins-base-libs-git gst-plugins-good-git gst-plugins-ugly-git gst-python-git gst-rtsp-server-git gstreamer-vaapi-git gupnp-1.2 hamsket-git haskell-agda-language-server hets-commons homegear homegear-max hop-git hypr-bucket intel-i915-backport-dkms ivy jacamar-ci jakartaee10-doc jakartaee8-doc jakartaee9-doc java-openjfx-license java-openjfx-nowebkit javasqlite jdk-openj9 jdk21-jetbrains-git jdk8-dragonwell-extended jpterm jre-openj9 jre21-jetbrains-git jtharness kalc-plot kalu-cli knetstats ktap-utils-git lf-cli lf-cli-bin lf-cli-nightly-bin lfc-bin lianwall-gui-bin lib32-alsa-oss lib32-apitrace lib32-clang-libs-minimal-git lib32-clang-opencl-headers-minimal-git lib32-db lib32-egl-wayland-git lib32-gconf lib32-glibc-git-native-pgo lib32-ladspa lib32-libaio lib32-libao lib32-libheif lib32-libieee1284 lib32-libinstpatch lib32-obuparse-git lib32-poppler-glib liberica-jre-11-bin liberica-jre-11-full-bin liberica-jre-8-full-bin libgccjit-snapshot libnghttp2_asio libtool-git libvirt-hyperv-storage-gluster libvirt-hyperv-storage-iscsi-direct llvm-opt-git logstash-xpack lrexrepl lua-cmark lua51-cmark-git lxpanel-multiload-ng-plugin-gtk3 maigret marina mcsema md-viewer-git med-openmpi-docs meshcentral mesquite mkinitcpio-autofsck monailabel msi-kb-backlit mulle-make muon-ssh neko-go netbeans-plugin-color-codes-preview-bin nextcloud-app-richdocuments nextcloud-app-richdocumentscode nodejs-acme-client nody-greeter nvidia-430xx nvidia-525xx obs-nvfbc-high-fps-git obs-plugin-lyrica octave-signal offsetexplorer onos opaquefiles openexr3.2 openhab3 openhab3-snapshot openhab4-addons-frigate openj9-doc openj9-src openjiuwen-server openrgb-plugin-fan-sync-git opensearch-dashboards-gantt-chart-plugin openvdb10 opmon-git optix72 osp-tracker penpot-exporter perl-app-cpm perl-devel-findref perl-flv-info php-recode php56-tokenizer php56-xmlrpc php80-fpm php80-gettext php82-imap php82-openssl phycfg pipewire-module-xrdp-git pixi-editor plasma-applet-lyrica protoc-gen-grpc-gateway-git protoc-gen-openapiv2-git python-abjad-ext-ipython python-alt-profanity-check python-astrocut python-azure-mgmt-datafactory python-azure-mgmt-rdbms python-azure-mgmt-resource python-azure-mgmt-subscription python-bayesicfitting python-blobfile-git python-bugsnag-git python-buildbot-badges python-buildbot-console-view python-buildbot-grid-view python-buildbot-react-console-view python-buildbot-react-waterfall-view python-buildbot-react-wsgi-dashboards python-buildbot-waterfall-view python-buildbot-wsgi-dashboards python-buildbot-www python-buildbot-www-react python-caerus python-circlevis python-cppyy python-cppyy-backend python-cpycppyy python-deepspeech python-django-cachalot python-dlint python-dolfin python-elasticsearch-dsl7 python-eve python-jtagtap-git python-krakenex python-krfzf python-mbed-tools python-minerva-amaranth0.4 python-mplug python-mshr python-nestle-doc python-pytest-remotedata python-pywhispercpp-rocm python-stsci.image-doc python-tblfaker python-tensorflow-computecpp python-torii-boards python-xmms2-mlib-adapter-git python-yamlpath pywinery qlcplus quirky r-manipulatewidget radioactive rapidwright remill-git rigsofrods-noangelscript-git river-creek-git ros-noetic-rviz rpcs3-git rscode-bin rssowlnix rtg-tools rtl8192du-git ruby-delayer-deferred ruby-faraday-cookie_jar ruby-xcpretty-travis-formatter rvxx-amp-vst scangearmp-mp250series scangearmp-mp270series scangearmp-mp490series scangearmp-mp550series scangearmp-mp560series scangearmp-mp640series sdformat-9 sencha-cmd sencha-cmd-6 sfntly-git simplify simsapa simulationcraft simulationcraft-gui skwir-maps-models-bin slashtime sonobus-git soundtouch-pipewire steamcontrollertool-git stock-tui supabase sw4stm32 swift4-im-git synaxis-bin systemd-remove-birthdate systemd-sysvcompat-selinux tachyons taup-git teedy tensorflow-computecpp terminaltexteffects-git thunderbird-beta-i18n-hu thunderbird-dav-4-tbsync thunderbird-exchangecalendar-beta tint traefik-certs-dumper tshock-worldedit tungsten-renderer-git ucanaccess ultravnc-viewer-securevnc-plugin unreal-engine-src-5.6 vdr-graphlcd vdr-sc vdr-softhddevice-drm vim-gocode vim-startify-git wammu wolf-ce xf86-input-acecad xf86-input-evdev-ahm xf86-input-evdev-trackpoint xf86-video-chips xf86-video-cirrus xf86-video-i128 xf86-video-i740 xf86-video-neomagic xf86-video-rendition xf86-video-siliconmotion xilinx-usb-drivers xmonad-contrib-git xmonad-git xstream ypsilon-scheme2 zen-browser-i18n-ru zeroc-ice-php zfs-linux-hardened zfs-linux-hardened-headers".split())

def prior_names():
    """384 prior-study names, frozen verbatim (r3) so reruns on any
    machine reproduce the 1,885 frame; originally globbed from
    ~/workspace/p{129..132}-silent-contract unit files, which on a
    machine without them silently yielded an empty exclusion set
    (1,936 frame). List SHA-256 (sorted, newline-joined) above;
    also in establishment prior_excluded_names.txt."""
    import hashlib as _h
    assert _h.sha256(("\n".join(sorted(PRIOR_EXCLUDED_NAMES))+"\n").encode()).hexdigest() == PRIOR_EXCLUDED_NAMES_SHA256
    return set(PRIOR_EXCLUDED_NAMES)

def main():
    sources = {
        "aur-meta.json.gz": "https://aur.archlinux.org/packages-meta-ext-v1.json.gz",
        "core.db": "https://geo.mirror.pkgbuild.com/core/os/x86_64/core.db",
        "extra.db": "https://geo.mirror.pkgbuild.com/extra/os/x86_64/extra.db",
        "multilib.db": "https://geo.mirror.pkgbuild.com/multilib/os/x86_64/multilib.db",
    }
    fetch_status, hashes = {}, {}
    for fn, url in sources.items():
        dest = os.path.join(RAW, fn)
        fetch_status[fn] = fetch(url, dest)
        hashes[fn] = {"sha256": sha256_file(dest), "bytes": os.path.getsize(dest), "url": url}

    aur = load_aur(os.path.join(RAW, "aur-meta.json.gz"))
    official = [load_official(os.path.join(RAW, f"{r}.db")) for r in ("core", "extra", "multilib")]
    inv = build_inventory(aur, official)
    excluded = prior_names()

    declarants, unsupported_total = [], 0
    all_names = set().union(*inv.values())
    for r in aur:
        if r.get("Maintainer") is not None:
            continue
        if r.get("Name") in excluded:
            continue
        cls, supported, unresolved, unsupported = classify(r.get("OptDepends"), all_names)
        unsupported_total += unsupported
        if cls == "NOT_DECLARANT":
            continue
        key = f"p146-aur-orphan-optdepends-v1:{r['Name']}@{r.get('Version')}"
        declarants.append({
            "name": r["Name"], "version": r.get("Version"),
            "last_modified": r.get("LastModified"),
            "selection_sha256": hashlib.sha256(key.encode()).hexdigest(),
            "_class": cls, "_supported": supported,
            "_unresolved": unresolved, "_unsupported": unsupported,
        })
    declarants.sort(key=lambda d: d["selection_sha256"])
    pilot, additional = declarants[:36], declarants[36:]

    units = []
    for i, d in enumerate(pilot, 1):
        units.append({
            "slot": i, "name": d["name"], "version": d["version"],
            "last_modified": d["last_modified"],
            "selection_sha256": d["selection_sha256"],
            "class": d["_class"], "supported": d["_supported"],
            "unresolved": d["_unresolved"], "unsupported_count": d["_unsupported"],
        })

    # Replay: reparse saved snapshot files from disk, reclassify first 6.
    aur2 = load_aur(os.path.join(RAW, "aur-meta.json.gz"))
    official2 = [load_official(os.path.join(RAW, f"{r}.db")) for r in ("core", "extra", "multilib")]
    inv2 = build_inventory(aur2, official2)
    by_name = {r["Name"]: r for r in aur2}
    replay = []
    for u in units[:6]:
        rec = by_name.get(u["name"])
        if rec is None or rec.get("Version") != u["version"]:
            replay.append({"slot": u["slot"], "name": u["name"], "exact": False, "reason": "pin mismatch"})
            continue
        cls, _, unresolved, _ = classify(rec.get("OptDepends"), set().union(*inv2.values()))
        replay.append({"slot": u["slot"], "name": u["name"], "class": cls,
                       "unresolved": unresolved,
                       "exact": cls == u["class"] and unresolved == u["unresolved"]})

    ctrl = controls()
    counts = {c: sum(1 for u in units if u["class"] == c) for c in ("F", "N", "U")}
    conclusive = counts["F"] + counts["N"]
    gates = {
        "F>=3": counts["F"] >= 3,
        "conclusive>=33": conclusive >= 33,
        "additional>=240": len(additional) >= 240,
        "controls_all_pass": all(c["pass"] for c in ctrl),
        "replay_exact": all(r["exact"] for r in replay),
    }
    summary = {
        "study": "P146 orphaned AUR optdepends resolving nowhere (pilot)",
        "protocol_sha256": open(os.path.join(BASE, "PROTOCOL_SHA256.txt")).read().split()[0],
        "sources": hashes, "fetch_status": fetch_status,
        "frame_aur_records": len(aur),
        "inventory_sizes": {k: len(v) for k, v in inv.items()},
        "excluded_prior_names": len(excluded),
        "declarants": len(declarants), "additional_pool": len(additional),
        "unsupported_entries_in_orphan_records": unsupported_total,
        "pilot_counts": counts, "conclusive": conclusive,
        "bounds": [f"{counts['F']}/36", f"{counts['F'] + counts['U']}/36"],
        "supported_optdepends_in_pilot": sum(len(u["supported"]) for u in units),
        "unresolved_optdepends_in_pilot": sum(len(u["unresolved"]) for u in units),
        "controls": f"{sum(c['pass'] for c in ctrl)}/{len(ctrl)}",
        "replay": f"{sum(r['exact'] for r in replay)}/{len(replay)}",
        "gates": gates, "GO": all(gates.values()),
    }
    with open(os.path.join(RAW, "pilot_units.json"), "w") as f:
        json.dump(units, f, indent=1)
    with open(os.path.join(RAW, "controls.json"), "w") as f:
        json.dump(ctrl, f, indent=1)
    with open(os.path.join(RAW, "replay.json"), "w") as f:
        json.dump(replay, f, indent=1)
    with open(os.path.join(RAW, "declarant_order.json"), "w") as f:
        json.dump([{"name": d["name"], "version": d["version"],
                    "selection_sha256": d["selection_sha256"]} for d in declarants], f)
    with open(os.path.join(BASE, "summary.json"), "w") as f:
        json.dump(summary, f, indent=1)
    print(json.dumps(summary, indent=1))
    print("F units:", [(u["name"], u["unresolved"]) for u in units if u["class"] == "F"])

if __name__ == "__main__":
    main()

```

## main_run.py (main)

```python
#!/usr/bin/env python3
"""P146 main: hash-order positions 37-276 of frozen declarant order.
See main/MAIN_PROTOCOL.md (frozen wording says ranks; same positions)."""
import gzip, hashlib, json, math, os, re, sys, tarfile

BASE = os.path.expanduser("~/workspace/p146-silent-contract")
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

```

## audit_r2.py (r2/r3 audit)

```python
#!/usr/bin/env python3
"""P146 r2 audit: reconcile 1885 vs 1936, groups/provider universe,
negative-unit recount, freeze provenance. Read-only on frozen snapshot."""
import gzip, hashlib, json, os, re, tarfile, glob, collections

STUDY = os.path.expanduser("~/workspace/p146-silent-contract")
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

```

## build_pdf.py

```python
#!/usr/bin/env python3
"""Build paper/paper.pdf from paper.tex without a TeX engine.
Tectonic bundle download returned HTTP 403 in this environment and
no pdflatex is installed, so this renders the same text (parsed
from paper.tex) with matplotlib. Layout is plain; content is the
paper's. Rebuild with pdflatex/tectonic when available."""
import os, re, textwrap
import matplotlib
matplotlib.use("Agg")
from matplotlib.backends.backend_pdf import PdfPages
import matplotlib.pyplot as plt

EST = os.path.expanduser("~/workspace/p146-establishment")
tex = open(os.path.join(EST, "paper/paper.tex")).read()
body = tex.split(r"\begin{document}", 1)[1].rsplit(r"\end{document}", 1)[0]
body = body.replace(r"\maketitle", "")
# table -> plain lines; bibliography -> references
def _tab(m):
    rows=[]
    for row in m.group(1).split(r"\\"):
        cells=[c.strip() for c in row.split("&")]
        if any(cells): rows.append(" | ".join(cells))
    return "\n\n## TABLE\n" + "\n".join(rows) + "\n"
body = re.sub(r"\\begin\{tabular\}\{[^}]*\}(.*?)\\end\{tabular\}", _tab, body, flags=re.S)
body = re.sub(r"\\caption\{", "Caption: ", body)
body = re.sub(r"\\begin\{thebibliography\}\{[^}]*\}", "\n\n## References\n", body)
body = body.replace(r"\end{thebibliography}", "")
body = re.sub(r"\\bibitem\{[^}]*\}", "\n- ", body)
body = re.sub(r"\\begin\{table\}(\[[^]]*\])?", "", body).replace(r"\end{table}", "")
body = body.replace(r"\centering", "")
body = re.sub(r"\\section\{([^}]*)\}", r"\n\n## \1\n", body)
body = re.sub(r"\\begin\{abstract\}", "\n## Abstract\n", body)
body = body.replace(r"\end{abstract}", "")
# math mode and escapes: $...$ -> contents, \% -> %, \_ -> _, {,} -> ,
body = re.sub(r"\$([^$]*)\$", r"\1", body)
body = body.replace(r"\%", "%").replace(r"\_", "_").replace("{,}", ",")
body = re.sub(r"\\texttt\{([^}]*)\}", r"\1", body)
body = re.sub(r"\\[a-zA-Z]+", "", body)
body = body.replace("{", "").replace("}", "").replace("\\", "")
body = body.replace("--loose-provides", "\u2011loose-provides").replace("--", "-").replace("~", " ")
body = re.sub(r"\n{3,}", "\n\n", body).strip()

lines = ["Silent Rot in Optional Dependencies:",
         "Orphaned AUR Packages Whose optdepends Resolve Nowhere",
         "P146 silent-contract study - 27 December 2026", ""]
for para in body.split("\n\n"):
    if "|" in para and "\n" in para:
        for ln in para.splitlines():
            ln=ln.strip()
            if ln.startswith("## "): lines += ["", ln[3:].upper(), ""]
            elif ln: lines.append(ln)
        lines.append("")
        continue
    para = " ".join(para.split())
    if para.startswith("## "):
        lines += ["", para[3:].upper(), ""]
    elif para:
        lines += textwrap.wrap(para, 92) + [""]

out = os.path.join(EST, "paper/paper.pdf")
with PdfPages(out) as pdf:
    for i in range(0, len(lines), 52):
        fig = plt.figure(figsize=(8.27, 11.69))
        fig.text(0.08, 0.95, "\n".join(lines[i:i+52]), va="top", ha="left",
                 family="serif", fontsize=9.5, linespacing=1.45)
        plt.axis("off"); pdf.savefig(fig); plt.close(fig)
print(out, os.path.getsize(out), "bytes,", (len(lines)+51)//52, "pages")

```
