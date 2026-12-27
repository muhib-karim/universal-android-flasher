import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import publish_stores as ps  # noqa: E402


class PublishStoresTests(unittest.TestCase):
    def test_required_assets(self):
        self.assertEqual(
            ps.required_assets("v2.2.2"),
            ("universal-android-flasher-v2.2.2.apk", "universal-android-flasher-v2.2.2.apk.sha256"),
        )

    def test_normalize_tag(self):
        self.assertEqual(ps.normalize_tag("2.2.2"), "v2.2.2")
        self.assertEqual(ps.normalize_tag("v2.2.2"), "v2.2.2")
        with self.assertRaises(ps.PublishError):
            ps.normalize_tag("  ")

    def test_parse_checksums(self):
        sha = "a" * 64
        out = ps.parse_checksums(f"{sha}  universal-android-flasher-v2.2.2.apk\n")
        self.assertEqual(out["universal-android-flasher-v2.2.2.apk"], sha)

    def test_obtainium_config(self):
        cfg = ps.check_obtainium_config()
        self.assertEqual(cfg["id"], ps.APP_ID)
        self.assertIn("universal-android-flasher", cfg["url"])

    def test_dry_run_report_covers_stores(self):
        stores = ps.load_stores()
        report = ps.build_report(
            "v2.2.2",
            "2.2.2",
            ps.DEFAULT_REPO,
            stores,
            ps.check_obtainium_config(),
            None,
            dry_run=True,
            env={},
        )
        ids = [c["id"] for c in report["channels"]]
        for expected in ("github-releases", "github-pages", "obtainium", "komi", "fdroid", "izzyondroid", "google-play"):
            self.assertIn(expected, ids)
        fdroid = next(c for c in report["channels"] if c["id"] == "fdroid")
        self.assertEqual(fdroid["status"], "auto-on-secret")
        self.assertIn("FDROID_GITLAB_TOKEN", fdroid["action"])
        manual = next(c for c in report["channels"] if c["id"] == "google-play")
        self.assertEqual(manual["status"], "manual")
        summary = ps.render_summary(report)
        self.assertIn("Store Distribution Report", summary)
        self.assertIn("Morphe note", summary)

    def test_stores_json_is_valid(self):
        stores = ps.load_stores()
        self.assertEqual(stores["appId"], ps.APP_ID)
        self.assertGreaterEqual(len(stores["stores"]), 6)

    def test_fdroid_recipe_matches_release(self):
        recipe = ps.fdroid_recipe_for_release("v2.2.2", "2.2.2")
        self.assertIn("versionName: 2.2.2", recipe)
        self.assertIn("versionCode: 31", recipe)
        self.assertIn("commit: v2.2.2", recipe)
        self.assertIn("CurrentVersionCode: 31", recipe)


if __name__ == "__main__":
    unittest.main()
