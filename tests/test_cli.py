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
