#!/usr/bin/env python3
"""P146 pilot: orphaned AUR optdepends resolving nowhere. See PILOT_PROTOCOL.md."""
import gzip, hashlib, io, json, os, re, sys, tarfile, urllib.request

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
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
