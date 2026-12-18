"""Vendored Battletest kernels: unchanged bytes, original tests still pass, self-check passes."""
import hashlib
import json
import runpy
import unittest
from pathlib import Path

from tier2.godotsim.kernels import battletest  # noqa: F401  (registers the bare module names)
from tier2.godotsim.kernels.battletest import original_test_chain_mr_sketch as original

DIR = Path(battletest.__file__).parent
# EncounterDemo and LightningField import encounter_demo / lightning_field, which stay in Battletest.
ORIGINAL_CLASSES = ("FinalInfliction", "Repeat", "Propagation", "PartyCycles", "StartThreshold")


class Vendor(unittest.TestCase):
    def test_bytes_match_provenance(self):
        prov = json.loads((DIR / "PROVENANCE.json").read_text())
        for name, sha in prov["files"].items():
            self.assertEqual(hashlib.sha256((DIR / name).read_bytes()).hexdigest(), sha, name)

    def test_original_tests(self):
        loader = unittest.TestLoader()
        suite = unittest.TestSuite(loader.loadTestsFromTestCase(getattr(original, c)) for c in ORIGINAL_CLASSES)
        result = unittest.TextTestRunner(verbosity=0, stream=open("/dev/null", "w")).run(suite)
        self.assertTrue(result.wasSuccessful(), result.failures + result.errors)
        self.assertGreaterEqual(result.testsRun, 20)

    def test_chain_self_check(self):
        runpy.run_path(str(DIR / "chain_mr_sketch.py"), run_name="__main__")


if __name__ == "__main__":
    unittest.main()
