import json
from pathlib import Path
import subprocess
import sys
import unittest
from backup_map import scan

class Tests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(Path("example.json").read_text())

    def test_database_and_external_volume(self):
        r = scan(self.data)
        self.assertTrue(r["services"][0]["database_hint"])
        self.assertIn("External volume", r["services"][0]["mounts"][0]["note"])
        self.assertIn("consistent-backup", r["notes"][0])

    def test_redaction(self):
        self.data["services"]["photos"]["environment"] = {"SECRET": "never-print-me"}
        output = json.dumps(scan(self.data))
        self.assertNotIn("/srv/example", output)
        self.assertNotIn("never-print-me", output)
        self.assertIn("/srv/example/photos", json.dumps(scan(self.data, True)))

    def test_tmpfs_and_anonymous(self):
        self.data["services"]["worker"]["volumes"].append({"type":"volume","target":"/cache"})
        m = scan(self.data)["services"][-1]["mounts"]
        self.assertIn("not persisted", m[0]["note"])
        self.assertIn("Anonymous", m[1]["note"])

    def test_short_syntax_and_inherited(self):
        self.data["services"]["worker"].update(volumes=["db:/cache"], volumes_from=["db"])
        r = scan(self.data)
        self.assertTrue(any("not normalized" in n for n in r["notes"]))
        self.assertTrue(any("inherited mounts" in n for n in r["notes"]))

    def test_cli_valid_json_output(self):
        p = subprocess.run([sys.executable,"backup_map.py","example.json","--json"], capture_output=True, check=True)
        self.assertEqual(len(json.loads(p.stdout)["services"]), 3)

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            scan({})
        p = subprocess.run([sys.executable,"backup_map.py","-"],input=b"{",capture_output=True)
        self.assertEqual(p.returncode,2)
        self.assertNotIn(b"Traceback",p.stderr)

if __name__ == "__main__":
    unittest.main()
