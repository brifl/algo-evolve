"""Exercise admission, logical identity and first-difference reporting through the CLI."""
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest


EXE, FIXTURES = map(Path, sys.argv[1:3])
del sys.argv[1:3]


class ReferenceCLI(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.config = self.root / "config.json"
        self.catalog = self.root / "catalog.json"
        self.manifest = json.loads((FIXTURES / "recall-run-v1.json").read_text())
        self.vectors = json.loads((FIXTURES / "platform-v1.json").read_text())
        self.logical = self.manifest["logical"]
        self.logical["founders"]["catalog"] = self.catalog.name

    def invoke(self, *args):
        return subprocess.run([EXE, *args], capture_output=True, text=True, check=False)

    def plan(self, *args):
        self.config.write_text(json.dumps(self.manifest))
        self.catalog.write_text(json.dumps(self.vectors))
        return self.invoke("plan", "--config", self.config, *args)

    def resolved(self, *args):
        result = self.plan(*args)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def rejected(self, reason):
        result = self.plan()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(reason, result.stderr)

    def test_logical_identity(self):
        plan = self.resolved()
        logical = plan["logical"]
        canonical = json.dumps({"schema": "algo-evolve.logical/1", "logical": logical},
                               sort_keys=True, separators=(",", ":")).encode()
        self.assertEqual(plan["logical_sha256"], hashlib.sha256(canonical).hexdigest())
        self.assertEqual([f["name"] for f in logical["founders"]], self.logical["founders"]["names"])
        self.assertEqual(logical["founders"][1]["sha256"],
                         "1a137133fe0d501ef3ddeb92e0528452dcfa1723a9f391ad217f5a3ffba90456")
        del self.logical["private_words"], self.logical["frame_work"], self.logical["tier_price"]
        self.manifest["physical"].update(backend="cuda", slice_work=1)
        changed = self.resolved("--backend", "reference", "--out", "elsewhere")
        self.assertEqual(changed["logical_sha256"], plan["logical_sha256"])
        self.assertEqual(changed["physical"]["backend"], "reference")
        self.assertEqual(changed["observation"]["output_dir"], "elsewhere")
        self.logical["founders"]["names"].reverse()
        self.assertNotEqual(self.resolved("--backend", "reference")["logical_sha256"], plan["logical_sha256"])

    def test_canonical_call_bytes(self):
        # Retain two unused definitions supplied in reverse ID order.
        self.vectors["genomes"]["test"] = {
            "main": [["CALL", 3, 7, 6, 5, 4]],
            "definitions": {str(i): [["IMM", 0, 0xabcdef01], ["ST", 3, 1]] for i in (7, 3, 0)}
        }
        self.logical.update(population=1, founders={"catalog": self.catalog.name, "names": ["test"]})
        expected = struct.pack("<HHBBBBI", 1, 3, 10, 7, 6, 5, 0x304)
        for i in (0, 3, 7):
            expected += struct.pack("<BBH", i, 2, 0)
            expected += struct.pack("<BBBBI", 0, 0, 0, 0, 0xabcdef01)
            expected += struct.pack("<BBBBI", 5, 3, 1, 0, 0)
        self.assertEqual(self.resolved()["logical"]["founders"][0]["sha256"],
                         hashlib.sha256(expected).hexdigest())

    def test_resolved_manifest(self):
        self.manifest = self.resolved()
        self.assertEqual(self.resolved(), self.manifest)
        self.vectors["genomes"]["always0"]["main"][0][2] = 1
        self.rejected("resolved founder material changed")

    def test_ring_admission(self):
        del self.logical["private_words"]
        self.logical.update(profile="ring-lut-v1", population=1)
        self.logical["founders"]["names"] = ["recall"]
        ring = self.vectors["rings"]["recall"]
        raw = struct.pack("<I", 5) + b"".join(bytes(pair) for pair in zip(ring["tables"], ring["initial"]))
        self.assertEqual(self.resolved()["logical"]["founders"][0]["sha256"], hashlib.sha256(raw).hexdigest())
        self.manifest["physical"]["slice_work"] = 4
        self.rejected("automatic slice")
        self.manifest["physical"]["slice_work"] = 5
        ring["output_site"] = 3
        self.rejected("OUTPUT_WIRING")
        del ring["output_site"], ring["input_sites"]
        self.assertEqual(self.resolved()["logical"]["founders"][0]["sha256"], hashlib.sha256(raw).hexdigest())

    def test_rejected_manifest(self):
        self.logical["population"] = 4.0
        self.rejected("exact integer")
        self.logical["population"] = 4
        self.logical["replicate_ids"] = [0, 0]
        self.rejected("duplicate logical ID")
        self.logical["replicate_ids"] = [0]
        self.logical["lifetime_work"] = (1 << 64) - 1
        self.resolved()  # Four bounded frames still fit.
        self.logical["frame_work"] = (1 << 64) - 1
        self.rejected("overflow")
        self.logical["lifetime_work"] = 4096
        self.logical["frame_work"] = 256
        self.logical["founders"]["names"][0] = "perceptron"
        self.rejected("perceptron")
        self.config.write_text('{"schema":"a","schema":"b"}')
        result = self.invoke("plan", "--config", self.config)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("duplicate key schema", result.stderr)

    def test_genome_bounds(self):
        self.logical["founders"]["names"][0] = "invalid"
        leaf = [["IMM", 0, 123]] * 8
        def call(i):
            return ["CALL", i, 0, 1, 2, 3]

        for main, defs, reason in [
            ([["IMM", 8, 0]], {}, "out of range"),
            ([["IN", 7, 4]], {}, "PORT_INDEX"),
            ([["END", 0]], {}, "OPERAND_COUNT"),
            ([["END"]], {"7": [["END"], ["END"]]}, "DEFINITION_OPCODE"),
            ([["END"]], {"3": [["LD", 4, 0]] * 2}, "out of range"),
            ([["END"]], {"0": leaf, "1": [call(0)] * 8, "2": [call(1)] * 2}, "DEFINITION_LIMIT"),
            ([["END"]], {str(i): [call(i-1)] * 2 if i else leaf for i in range(4)}, "DEFINITION_LIMIT"),
        ]:
            with self.subTest(reason=reason, definitions=list(defs)):
                self.vectors["genomes"]["invalid"] = {"main": main, "definitions": defs}
                self.rejected(reason)

    def test_tampered_charge(self):
        self.vectors["recall"]["cases"][0][4] += 1
        self.catalog.write_text(json.dumps(self.vectors))
        result = self.invoke("conform", "--vectors", self.catalog, "--backend", "reference")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stderr.strip(), "FAIL recall[0,0,0].vm slice=1 vm_work: expected 46, actual 45")


if __name__ == "__main__":
    unittest.main()
