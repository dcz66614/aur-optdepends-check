# P146 verify, tests and summaries (verbatim, r3)
Unit tests: 8 (test_cli.py below). verify.py: 11/11 checks pass (rerun r3).

## tests/test_cli.py

```python
import gzip, io, json, os, subprocess, sys, tarfile, tempfile, unittest

SRC = os.path.join(os.path.dirname(__file__), "..", "src", "aur_optdepends_check.py")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import aur_optdepends_check as cli

def make_fixtures(d):
    aur = [
        {"Name": "orphan-a", "Version": "1.0-1", "Maintainer": None,
         "OptDepends": ["git: VCS", "gone-pkg: feature"], "Provides": []},
        {"Name": "orphan-b", "Version": "2.0-1", "Maintainer": None,
         "OptDepends": ["java-runtime", "python>=3.10"], "Provides": ["virt-a"]},
        {"Name": "kept-c", "Version": "1.0-1", "Maintainer": "someone",
         "OptDepends": ["gone-pkg"], "Provides": []},
        {"Name": "git", "Version": "2.0-1", "Maintainer": "x", "OptDepends": [], "Provides": []},
    ]
    meta = os.path.join(d, "meta.json.gz")
    with gzip.open(meta, "wt") as f:
        json.dump(aur, f)
    db = os.path.join(d, "core.db")
    with tarfile.open(db, "w:gz") as tf:
        for name, provides in [("python", []), ("jdk", ["java-runtime=21"])]:
            desc = f"%NAME%\n{name}\n\n%PROVIDES%\n" + "\n".join(provides) + "\n"
            data = desc.encode()
            info = tarfile.TarInfo(f"{name}-1.0-1/desc")
            info.size = len(data)
            tf.addfile(info, io.BytesIO(data))
    return meta, db

class TestCli(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.meta, self.db = make_fixtures(self.d)

    def run_cli(self, *extra):
        return subprocess.run([sys.executable, SRC, "--aur-meta", self.meta,
                               "--official-db", self.db, *extra],
                              capture_output=True, text=True, timeout=60)

    def test_parse_entry(self):
        self.assertEqual(cli.parse_entry("git: VCS support"), ("git", None, None))
        self.assertEqual(cli.parse_entry("python>=3.10"), ("python", ">=", "3.10"))
        self.assertIsNone(cli.parse_entry("Bad Name!"))
        self.assertIsNone(cli.parse_entry(42))

    def test_single_f(self):
        r = self.run_cli("--package", "orphan-a")
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout)
        self.assertEqual(out["class"], "F")
        self.assertEqual(out["unresolved"], ["gone-pkg"])

    def test_single_n_provides(self):
        r = self.run_cli("--package", "orphan-b")
        out = json.loads(r.stdout)
        self.assertEqual(out["class"], "N")

    def test_aggregate_orphans_only(self):
        r = self.run_cli("--orphans")
        out = json.loads(r.stdout)
        self.assertEqual(out["orphan_declarants"], 2)
        self.assertEqual(out["counts"], {"F": 1, "N": 1})

    def test_loose_provides(self):
        # strict drops uppercase provides; loose includes it
        aur=[{"Name":"orphan-x","Version":"1-1","Maintainer":None,
              "OptDepends":["NTSYNC-MODULE"],"Provides":[]},
             {"Name":"prov","Version":"1-1","Maintainer":"x","OptDepends":[],
              "Provides":["NTSYNC-MODULE"]}]
        meta=os.path.join(self.d,"meta2.json.gz")
        with gzip.open(meta,"wt") as f: json.dump(aur,f)
        for extra,cls in [([],"NOT_DECLARANT"),(["--loose-provides"],"NOT_DECLARANT")]:
            r=subprocess.run([sys.executable,SRC,"--aur-meta",meta,"--official-db",self.db,
                              "--package","orphan-x",*extra],capture_output=True,text=True,timeout=60)
            self.assertEqual(json.loads(r.stdout)["class"],cls)
        # loose inventory contains the uppercase provides name
        inv=cli.build_inventory(aur,[],loose=True)
        self.assertIn("NTSYNC-MODULE",inv["aur_provides"])
        inv2=cli.build_inventory(aur,[])
        self.assertNotIn("NTSYNC-MODULE",inv2["aur_provides"])

    def test_missing_package_fails_closed(self):
        r = self.run_cli("--package", "nope")
        self.assertEqual(r.returncode, 2)

    def test_corrupt_meta_fails_closed(self):
        bad = os.path.join(self.d, "bad.gz")
        open(bad, "wb").write(b"not gzip")
        r = subprocess.run([sys.executable, SRC, "--aur-meta", bad,
                            "--official-db", self.db, "--orphans"],
                           capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 2)

    def test_missing_db_fails_closed(self):
        r = subprocess.run([sys.executable, SRC, "--aur-meta", self.meta,
                            "--official-db", os.path.join(self.d, "absent.db"),
                            "--orphans"], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 2)

if __name__ == "__main__":
    unittest.main()

```

## scripts/verify.py

```python
#!/usr/bin/env python3
"""Verify P146 establishment consistency against study summaries."""
import json, os, subprocess, sys

EST = os.path.expanduser("~/workspace/p146-establishment")
STUDY = os.path.expanduser("~/workspace/p146-silent-contract")

def main():
    pilot = json.load(open(os.path.join(STUDY, "summary.json")))
    main_s = json.load(open(os.path.join(STUDY, "main", "summary.json")))
    checks = []
    checks.append(("pilot GO", pilot["GO"] is True))
    checks.append(("pilot F=3", pilot["pilot_counts"] == {"F": 3, "N": 33, "U": 0}))
    checks.append(("main PASS", main_s["PASS"] is True))
    checks.append(("main F=22/240", main_s["counts"] == {"F": 22, "N": 218, "U": 0}))
    for rel in ["README.md", "RESULTS_SUMMARY.md", "paper/paper.tex",
                "src/aur_optdepends_check.py", "tests/test_cli.py", "BRIEF.md"]:
        checks.append((f"exists {rel}", os.path.exists(os.path.join(EST, rel))))
    r = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s",
                        os.path.join(EST, "tests")], capture_output=True, text=True, timeout=300)
    checks.append(("unit tests pass", r.returncode == 0))
    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
    print(f"{sum(ok for _, ok in checks)}/{len(checks)} checks pass")
    return 0 if all(ok for _, ok in checks) else 1

if __name__ == "__main__":
    sys.exit(main())

```

## pilot summary.json

```json
{
 "study": "P146 orphaned AUR optdepends resolving nowhere (pilot)",
 "protocol_sha256": "0e2e7aa7791b2ba9fe8365b57b4f3199e14dca3faf9f1896d2b0cebbf31ae80a",
 "sources": {
  "aur-meta.json.gz": {
   "sha256": "424a305035023f230c486b02e077d4b909adf65aa7f1e3484a159ad9d28bd7c4",
   "bytes": 15678603,
   "url": "https://aur.archlinux.org/packages-meta-ext-v1.json.gz"
  },
  "core.db": {
   "sha256": "0afbb43cfc04b4d676e626015756d2f7af6dc87c418e4f00c5d622859e9396c2",
   "bytes": 131635,
   "url": "https://geo.mirror.pkgbuild.com/core/os/x86_64/core.db"
  },
  "extra.db": {
   "sha256": "a24b44097c1a33ba489af1baf26b1558426cf0107edcb5832fb70df85b6ca0ad",
   "bytes": 9188987,
   "url": "https://geo.mirror.pkgbuild.com/extra/os/x86_64/extra.db"
  },
  "multilib.db": {
   "sha256": "b3084b83f29a348824fb7d66eae7be1283485bef7710042b9b4109a836fd0567",
   "bytes": 86436,
   "url": "https://geo.mirror.pkgbuild.com/multilib/os/x86_64/multilib.db"
  }
 },
 "fetch_status": {
  "aur-meta.json.gz": "cached",
  "core.db": "cached",
  "extra.db": "cached",
  "multilib.db": "cached"
 },
 "frame_aur_records": 131842,
 "inventory_sizes": {
  "aur_names": 131842,
  "aur_provides": 49804,
  "official_names": 15846,
  "official_provides": 7440
 },
 "excluded_prior_names": 384,
 "declarants": 1885,
 "additional_pool": 1849,
 "unsupported_entries_in_orphan_records": 5,
 "pilot_counts": {
  "F": 3,
  "N": 33,
  "U": 0
 },
 "conclusive": 36,
 "bounds": [
  "3/36",
  "3/36"
 ],
 "supported_optdepends_in_pilot": 96,
 "unresolved_optdepends_in_pilot": 3,
 "controls": "12/12",
 "replay": "6/6",
 "gates": {
  "F>=3": true,
  "conclusive>=33": true,
  "additional>=240": true,
  "controls_all_pass": true,
  "replay_exact": true
 },
 "GO": true
}
```

## main summary.json

```json
{
 "study": "P146 main (ranks 37-276, pilot not pooled)",
 "main_protocol_sha256": "cd8bd68c0fd6f713334a83eb0627441bfdc9baa6c1ba5c7700596306ae5c5a64",
 "counts": {
  "F": 22,
  "N": 218,
  "U": 0
 },
 "conclusive": 240,
 "rate_F": "22/240",
 "wilson95": [
  0.0613,
  0.1349
 ],
 "bounds": [
  "22/240",
  "22/240"
 ],
 "supported_optdepends": 608,
 "unresolved_optdepends": 25,
 "controls": "12/12",
 "replay": "6/6",
 "audit": {
  "f_units_checked": 22,
  "agree": 22
 },
 "gates": {
  "eligible_240": true,
  "conclusive>=228": true,
  "F>=12": true,
  "controls_12/12": true,
  "replay_exact": true,
  "audit_agree_all_F": true,
  "http_429_zero": true
 },
 "PASS": true,
 "pilot_separate": {
  "F": 3,
  "N": 33,
  "U": 0
 }
}
```

## AUDIT_R2.json

```json
{
 "reconcile": {
  "orphan_records": 15416,
  "orphan_declarants_all": 1936,
  "counts_all": {
   "N": 1754,
   "F": 182
  },
  "excluded_prior_names_total": 384,
  "excluded_that_are_orphan_declarants": 51,
  "counts_excluded": {
   "N": 48,
   "F": 3
  },
  "study_declarants": 1885,
  "counts_study_frame": {
   "N": 1706,
   "F": 179
  },
  "identity": "1885 + 51 = 1936",
  "census_rate_all": "182/1936",
  "frame_rate_study": "179/1885",
  "excluded_rate": "3/51"
 },
 "universe_sizes": {
  "aur_names": 131842,
  "aur_provides_strict": 49804,
  "aur_provides_loose": 50310,
  "official_names": 15846,
  "official_provides_strict": 7440,
  "official_provides_loose": 7537,
  "official_groups": 106,
  "aur_groups": 876,
  "aur_package_bases": 123828
 },
 "unresolved_names_pilot": [
  "android-x86-64-openssh",
  "python-pymic",
  "tree-sitter-markdown-inline"
 ],
 "unresolved_names_main": [
  "android-x86-openssh",
  "clang-miminal-git",
  "deepin-manual",
  "file-roller-pantheon",
  "gnome-themes-standard",
  "gocr",
  "linux-ck-fbcondecor",
  "linux-fbcondecor",
  "linux-rt-bfq",
  "linvst3-x-bin",
  "livestreamer",
  "minetest-usrdir_patch",
  "nerd-fonts-jetbrains-mono",
  "pantheon-dock-instctl-git",
  "pdfjam",
  "python-notebook",
  "python-pymic",
  "python-venv",
  "python2-pygraphviz",
  "qemu-kvm",
  "r-rnaseqrdata",
  "solr-undertow",
  "update-ssh-keys",
  "wingpanel-standalone-git"
 ],
 "unresolved_names_all_distinct": [
  "android-x86-64-openssh",
  "android-x86-openssh",
  "clang-miminal-git",
  "deepin-manual",
  "file-roller-pantheon",
  "gnome-themes-standard",
  "gocr",
  "linux-ck-fbcondecor",
  "linux-fbcondecor",
  "linux-rt-bfq",
  "linvst3-x-bin",
  "livestreamer",
  "minetest-usrdir_patch",
  "nerd-fonts-jetbrains-mono",
  "pantheon-dock-instctl-git",
  "pdfjam",
  "python-notebook",
  "python-pymic",
  "python-venv",
  "python2-pygraphviz",
  "qemu-kvm",
  "r-rnaseqrdata",
  "solr-undertow",
  "tree-sitter-markdown-inline",
  "update-ssh-keys",
  "wingpanel-standalone-git"
 ],
 "unresolved_names_all_count": 26,
 "package_base_clustering": {
  "pilot": {
   "units": 36,
   "distinct_package_bases": 36,
   "f_units": 3,
   "distinct_f_package_bases": 3,
   "package_base_f_rate": "3/36",
   "duplicate_bases": []
  },
  "main": {
   "units": 240,
   "distinct_package_bases": 239,
   "f_units": 22,
   "distinct_f_package_bases": 22,
   "package_base_f_rate": "22/239",
   "duplicate_bases": [
    "beats-oss"
   ]
  },
  "pilot_plus_main": {
   "units": 276,
   "distinct_package_bases": 275,
   "f_units": 25,
   "distinct_f_package_bases": 25,
   "package_base_f_rate": "25/275",
   "duplicate_bases": [
    "beats-oss"
   ]
  }
 },
 "loose_provides_dropped_by_strict_entry_re": {
  "aur": 506,
  "official": 97,
  "total": 603
 },
 "unresolved_in_official_groups": [],
 "unresolved_in_aur_groups": [],
 "unresolved_in_loose_provides": [],
 "unresolved_in_package_bases": [],
 "class_flips_by_expanded_universe": {
  "strict (study)": [],
  "+official groups": [],
  "+AUR groups": [],
  "+all groups": [],
  "+loose provides (case/epoch/.so)": [],
  "+PackageBase names": [],
  "+everything": []
 },
 "negative_audit": {
  "n_units_recounted": 251,
  "supported_entries_rechecked": 604,
  "entries_failing_all_arms": [],
  "sample_every_8th": [
   {
    "name": "ttcut",
    "version": "0.19.6-2",
    "optdepends": [
     "mjpegtools",
     "mplayer",
     "transcode"
    ]
   },
   {
    "name": "kea-git",
    "version": "r1-1",
    "optdepends": [
     "mariadb",
     "postgresql"
    ]
   },
   {
    "name": "python-gluonnlp",
    "version": "0.5.0-1",
    "optdepends": [
     "python-jieba",
     "python-nltk"
    ]
   },
   {
    "name": "python-blue-loader",
    "version": "0.1.54-3",
    "optdepends": [
     "python-pyscard"
    ]
   },
   {
    "name": "jtaghal-git",
    "version": "r42.c76f8fe-1",
    "optdepends": [
     "libusb",
     "libftd2xx"
    ]
   },
   {
    "name": "check_postgres",
    "version": "2.25.0-1",
    "optdepends": [
     "postgresql"
    ]
   },
   {
    "name": "python-banana-hep",
    "version": "0.6.5-1",
    "optdepends": [
     "lhapdf",
     "python-eko"
    ]
   },
   {
    "name": "revit",
    "version": "20070804-3",
    "optdepends": [
     "libewf"
    ]
   },
   {
    "name": "ccstheia",
    "version": "1.4.1.00001-2",
    "optdepends": [
     "ttf-dejavu"
    ]
   },
   {
    "name": "gpgpwd-git",
    "version": "0.7.2.r8.ga6fa6a1-2",
    "optdepends": [
     "git",
     "xclip",
     "wl-clipboard"
    ]
   },
   {
    "name": "trashd-git",
    "version": "r58.a82039a-1",
    "optdepends": [
     "udisks2"
    ]
   },
   {
    "name": "apt-cacher-ng",
    "version": "3.7.5-1",
    "optdepends": [
     "mailcap"
    ]
   },
   {
    "name": "webots-nightly",
    "version": "2023a_2022_11_21-1",
    "optdepends": [
     "alsa-lib",
     "cairo",
     "dbus",
     "desktop-file-utils",
     "expat",
     "fontconfig",
     "gdk-pixbuf2",
     "hicolor-icon-theme",
     "jre-openjdk-headless",
     "libcups",
     "libglvnd",
     "libjpeg-turbo",
     "libpulse",
     "libxaw",
     "libxcb",
     "libxcomposite",
     "libxcursor",
     "libxdamage",
     "libxext",
     "libxfixes",
     "libxi",
     "libxkbcommon",
     "libxkbcommon-x11",
     "libxrandr",
     "libxrender",
     "libxtst",
     "nspr",
     "nss",
     "openal",
     "openssl",
     "pango",
     "qt5-base",
     "qt5-declarative",
     "qt5-location",
     "qt5-multimedia",
     "qt5-webchannel",
     "qt5-webengine",
     "qt5-websockets",
     "xorg-server",
     "zlib"
    ]
   },
   {
    "name": "dafs-git",
    "version": "r108.e9cc15c-1",
    "optdepends": [
     "glpk"
    ]
   },
   {
    "name": "plasma6-applets-plasmavantage",
    "version": "0.29-2",
    "optdepends": [
     "lenovolegionlinux-git"
    ]
   },
   {
    "name": "moonray",
    "version": "1.4.0.0-1",
    "optdepends": [
     "intel-oneapi-mkl"
    ]
   },
   {
    "name": "peasy-git",
    "version": "v0.13.r0.g4e19030-1",
    "optdepends": [
     "python",
     "lua51"
    ]
   },
   {
    "name": "mako-no-blur-git",
    "version": "v1.6.r10.gfe7f494-1",
    "optdepends": [
     "jq"
    ]
   },
   {
    "name": "fcitx5-cn-meta",
    "version": "5.0.23-2",
    "optdepends": [
     "fcitx5-qt4",
     "fcitx5-material-color",
     "fcitx5-nord",
     "fcitx5-pinyin-moegirl",
     "fcitx5-pinyin-custom-pinyin-dictionary"
    ]
   },
   {
    "name": "android-riscv64-libwmf",
    "version": "0.2.13-4",
    "optdepends": [
     "android-riscv64-gdk-pixbuf2"
    ]
   },
   {
    "name": "funkin-psych-git",
    "version": "0.7.3.r0.g2dfa2777-2",
    "optdepends": [
     "vlc",
     "gamemode"
    ]
   },
   {
    "name": "aarchup-git",
    "version": "2.1.7-1",
    "optdepends": [
     "auracle"
    ]
   },
   {
    "name": "electron-ssr",
    "version": "0.2.7-2",
    "optdepends": [
     "libsodium"
    ]
   },
   {
    "name": "macports-base",
    "version": "1:2.5.4-6",
    "optdepends": [
     "rsync",
     "nmtree"
    ]
   },
   {
    "name": "retrosmart-kvantum-theme",
    "version": "1.0b-1",
    "optdepends": [
     "xcursor-retrosmart",
     "retrosmart-aurorae-themes",
     "retrosmart-icon-theme",
     "retrosmart-xfwm4-themes",
     "retrosmart-openbox-themes"
    ]
   },
   {
    "name": "styli.sh-git",
    "version": "r114.9535177-1",
    "optdepends": [
     "feh",
     "nitrogen",
     "python-pywal"
    ]
   },
   {
    "name": "python-pyraf",
    "version": "2.2.2-1",
    "optdepends": [
     "ipython"
    ]
   },
   {
    "name": "kakoune.cr-git",
    "version": "r230.43d4276-1",
    "optdepends": [
     "fzf",
     "bat",
     "fd",
     "ripgrep"
    ]
   },
   {
    "name": "havoc-c2-git",
    "version": "r619.f163210-1",
    "optdepends": [
     "qt5-wayland"
    ]
   },
   {
    "name": "gtk-theme-macos-mojave",
    "version": "v1-2",
    "optdepends": [
     "gnome-shell"
    ]
   }
  ]
 },
 "unsupported_in_study_declarants": [
  {
   "unit": "fdpp-git",
   "entry": "COMMAND.COM",
   "loose_name": "COMMAND.COM",
   "loose_resolves": false
  },
  {
   "unit": "proton-cachyos-native-msgwaitall",
   "entry": "NTSYNC-MODULE",
   "loose_name": "NTSYNC-MODULE",
   "loose_resolves": true
  }
 ],
 "unsupported_in_sampled_units": [],
 "unsupported_all_nonexcluded_orphans": [
  {
   "unit": "fdpp-git",
   "entry": "COMMAND.COM",
   "loose_name": "COMMAND.COM",
   "is_declarant": true
  },
  {
   "unit": "owasp-threat-dragon",
   "entry": "hunspell-en_US",
   "loose_name": "hunspell-en_US",
   "is_declarant": false
  },
  {
   "unit": "ponysay-free",
   "entry": "util-say:",
   "loose_name": null,
   "is_declarant": false
  },
  {
   "unit": "proton-cachyos-native-msgwaitall",
   "entry": "NTSYNC-MODULE",
   "loose_name": "NTSYNC-MODULE",
   "is_declarant": true
  },
  {
   "unit": "python-pyxmpp2-git",
   "entry": "python-dnspython:",
   "loose_name": null,
   "is_declarant": false
  }
 ],
 "provenance": {
  "aur-meta.json.gz": {
   "sha256": "424a305035023f230c486b02e077d4b909adf65aa7f1e3484a159ad9d28bd7c4",
   "bytes": 15678603
  },
  "core.db": {
   "sha256": "0afbb43cfc04b4d676e626015756d2f7af6dc87c418e4f00c5d622859e9396c2",
   "bytes": 131635
  },
  "extra.db": {
   "sha256": "a24b44097c1a33ba489af1baf26b1558426cf0107edcb5832fb70df85b6ca0ad",
   "bytes": 9188987
  },
  "multilib.db": {
   "sha256": "b3084b83f29a348824fb7d66eae7be1283485bef7710042b9b4109a836fd0567",
   "bytes": 86436
  },
  "PILOT_PROTOCOL.md": {
   "sha256": "0e2e7aa7791b2ba9fe8365b57b4f3199e14dca3faf9f1896d2b0cebbf31ae80a",
   "bytes": 2676
  },
  "NOVELTY.md": {
   "sha256": "93fb21d931c3bbc78c534c6d5365f35530f1f3854f94036a34511365ec8f17d9",
   "bytes": 1548
  },
  "main/MAIN_PROTOCOL.md": {
   "sha256": "cd8bd68c0fd6f713334a83eb0627441bfdc9baa6c1ba5c7700596306ae5c5a64",
   "bytes": 1549
  }
 }
}
```
