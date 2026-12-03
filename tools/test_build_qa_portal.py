import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from urllib.parse import urlparse, unquote

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_qa_portal import prepare, ROOT
from gen_server_lists import load_catalog, build_v1, build_v2


class BundleTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.out = self.root / "bundle"
        self.artifacts = self.root / "input"
        self.artifacts.mkdir()
        # Explicitly fake test bytes; never shipped as game artifacts.
        self.meta = {"version": "2.0.0", "url": "https://producer.invalid/launcher.exe", "size": 17, "sha256": hashlib.sha256(b"fake test fixture").hexdigest(), "mirrors": ["https://public.invalid/old.exe"]}
        (self.artifacts / "launcher.exe").write_bytes(b"fake test fixture")
        self.pc = self.root / "pc.json"
        self.pc.write_text(json.dumps(self.meta))

    def build(self, **kw):
        return prepare(ROOT / "servers-v3.json", self.out, "http://127.0.0.1:8466/qa/", **kw)

    def test_missing_artifacts_have_no_public_download_even_before_js(self):
        report = self.build()
        self.assertFalse(report["android_ready"])
        self.assertFalse(report["pc_launcher_ready"])
        html = (self.out / "index.html").read_text(encoding="utf-8")
        self.assertIn('id="qa-bundle"', html)
        self.assertNotRegex(html, r'id="dl-(pc|and)" href=')
        self.assertNotIn('v1.9.0', html)
        manifest = json.loads((self.out / "android.json").read_text())
        self.assertEqual(manifest["manifest_url"], "http://127.0.0.1:8466/qa/android.json")
        self.assertEqual(manifest["manifest_mirrors"], [])

    def test_producer_bytes_verified_copied_and_public_mirrors_removed(self):
        report = self.build(pc_path=self.pc, artifacts=self.artifacts)
        self.assertTrue(report["pc_launcher_ready"])
        pc = json.loads((self.out / "pc-launcher.json").read_text())
        self.assertEqual(pc["url"], "http://127.0.0.1:8466/qa/artifacts/launcher.exe")
        self.assertEqual(pc["mirrors"], [])
        self.assertEqual((self.out / "artifacts/launcher.exe").read_bytes(), b"fake test fixture")

    def test_bad_hash_rejected_before_output(self):
        (self.artifacts / "launcher.exe").write_bytes(b"wrong test bytes!")
        with self.assertRaisesRegex(ValueError, "SHA256"):
            self.build(pc_path=self.pc, artifacts=self.artifacts)
        self.assertFalse(self.out.exists())

    def test_old_producer_rejected(self):
        self.meta["version"] = "1.9.0"
        self.pc.write_text(json.dumps(self.meta))
        with self.assertRaisesRegex(ValueError, "2.0.0"):
            self.build(pc_path=self.pc, artifacts=self.artifacts)

    def test_existing_bundle_cannot_be_overwritten(self):
        self.build()
        with self.assertRaisesRegex(ValueError, "immutable"):
            self.build()

    def test_external_http_host_rejected(self):
        with self.assertRaisesRegex(ValueError, "HTTPS"):
            prepare(ROOT / "servers-v3.json", self.out, "http://example.invalid/")

    def test_android_rebuilds_only_verified_current_artifacts(self):
        game = dict(self.meta, version_code=30500)
        launcher = dict(self.meta, version_code=12)
        producer = {"game": {"package": "com.durango.offserver", "version": "3.5.0", "builds": {"arm64-v8a": game}}, "launcher": launcher, "history": [{"version": "3.4.0"}], "manifest_url": "https://public.invalid/android.json"}
        source = self.root / "android.json"
        source.write_text(json.dumps(producer))
        report = self.build(android_path=source, artifacts=self.artifacts)
        self.assertTrue(report["android_ready"])
        result = json.loads((self.out / "android.json").read_text())
        self.assertEqual(result["game"]["builds"]["arm64-v8a"]["version_code"], 30500)
        self.assertEqual(result["launcher"]["version_code"], 12)
        self.assertEqual(result["history"], [])
        self.assertNotIn("public.invalid", json.dumps(result))

    def test_android_wrong_game_code_creates_nothing(self):
        producer = {"game": {"package": "com.durango.offserver", "version": "3.5.0", "builds": {"arm64-v8a": dict(self.meta, version_code=30400)}}, "launcher": dict(self.meta, version_code=12)}
        source = self.root / "android.json"
        source.write_text(json.dumps(producer))
        with self.assertRaisesRegex(ValueError, "30500"):
            self.build(android_path=source, artifacts=self.artifacts)
        self.assertFalse(self.out.exists())

    def test_x86_only_game_is_not_ready_for_launcher(self):
        for abis in [("x86",), ("x86_64",), ("x86", "x86_64")]:
            with self.subTest(abis=abis):
                self.out = self.root / ("bundle-" + "-".join(abis))
                producer = {"game": {"package": "com.durango.offserver", "version": "3.5.0", "builds": {abi: dict(self.meta, version_code=30500) for abi in abis}}, "launcher": dict(self.meta, version_code=12)}
                source = self.root / "android.json"
                source.write_text(json.dumps(producer))
                with self.assertRaisesRegex(ValueError, "ARM"):
                    self.build(android_path=source, artifacts=self.artifacts)
                self.assertFalse(self.out.exists())

    def test_special_filename_round_trips_through_artifact_url(self):
        name = "launcher#rc.exe"
        (self.artifacts / name).write_bytes(b"fake test fixture")
        self.meta["url"] = "https://producer.invalid/launcher%23rc.exe"
        self.pc.write_text(json.dumps(self.meta))
        report = self.build(pc_path=self.pc, artifacts=self.artifacts)
        self.assertTrue(report["pc_launcher_ready"])
        pc = json.loads((self.out / "pc-launcher.json").read_text())
        url = urlparse(pc["url"])
        self.assertEqual(url.fragment, "")
        self.assertEqual(unquote(url.path.rsplit("/", 1)[-1]), name)
        self.assertEqual((self.out / "artifacts" / name).read_bytes(), b"fake test fixture")

    def test_approved_layout_has_separate_named_manifests_and_exact_catalog_bytes(self):
        report = self.build(layout="portal")
        self.assertEqual(report["portal_url"], "http://127.0.0.1:8466/qa/portal/")
        self.assertTrue((self.out / "portal/index.html").exists())
        self.assertIn('data-layout="portal"', (self.out / "portal/index.html").read_text(encoding="utf-8"))
        self.assertEqual((self.out / "servers-v3.qa.json").read_bytes(), (ROOT / "servers-v3.json").read_bytes())
        manifest = json.loads((self.out / "android-qa.json").read_text())
        self.assertEqual(manifest["manifest_url"], "", "QA profile pins its URL; no alias-to-alias relocation")
        self.assertTrue((self.out / "pc-launcher-qa.json").exists())
        for alias, target in report["local_aliases"].items():
            self.assertEqual((self.out / alias).read_bytes(), (self.out / target).read_bytes())
        self.assertEqual(report["local_aliases"]["android.json"], "android-qa.json")
        self.assertEqual(report["local_aliases"]["servers-v3.json"], "servers-v3.qa.json")
        self.assertFalse((self.out / "launcher-qa.json").exists(), "never fabricate the executable's runtime profile")

    def test_qa_filename_does_not_relax_runtime_version_policy(self):
        producer = {"game": {"package": "com.durango.offserver", "version": "3.5.0", "builds": {"arm64-v8a": dict(self.meta, version_code=30500)}}, "launcher": dict(self.meta, version="2.0.0-qa", version_code=12)}
        source = self.root / "android.json"
        source.write_text(json.dumps(producer))
        with self.assertRaisesRegex(ValueError, "2.0.0/code12"):
            self.build(android_path=source, artifacts=self.artifacts, layout="portal")
        self.assertFalse(self.out.exists())
        producer["launcher"]["version"] = "2.0.0"
        source.write_text(json.dumps(producer))
        report = self.build(android_path=source, artifacts=self.artifacts, layout="portal")
        self.assertTrue(report["android_ready"])
        manifest = json.loads((self.out / "android-qa.json").read_text())
        self.assertEqual(manifest["launcher"]["version"], "2.0.0")
        self.assertEqual(manifest["launcher"]["version_code"], 12)

    def test_qa_generated_lists_do_not_copy_frozen_public_lists(self):
        self.build(layout="portal")
        catalog = load_catalog(str(ROOT / "servers-v3.json"))
        for name, build in (("servers.json", build_v1), ("servers-v2.json", build_v2)):
            self.assertEqual(json.loads((self.out / name).read_text(encoding="utf-8")), build(catalog))
            self.assertNotEqual((self.out / name).read_bytes(), (ROOT / name).read_bytes())


if __name__ == "__main__":
    unittest.main()
