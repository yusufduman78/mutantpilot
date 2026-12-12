import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import ProxyHandler, build_opener

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from launch_workspace import (
    ENTRY, REQUIRED_ASSETS, ROOT, WORKSPACE_ASSETS, WORKSPACE_ENTRY, check_assets, make_server,
)


class WorkspaceLauncherTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="mutantpilot launch ")
        self.addCleanup(temporary.cleanup)
        self.checkout = Path(temporary.name)
        self.script = self.checkout / "scripts" / "launch_workspace.py"
        self.script.parent.mkdir()
        shutil.copyfile(ROOT / "scripts" / "launch_workspace.py", self.script)
        for asset in REQUIRED_ASSETS:
            self.write_file(asset, "fixture")

    def write_file(self, name, body):
        path = self.checkout / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")

    def add_workspace(self):
        for asset in WORKSPACE_ASSETS:
            self.write_file(asset, "workspace fixture")

    def launcher(self, *arguments):
        return subprocess.run(
            [sys.executable, "-I", "-S", str(self.script), *arguments],
            cwd=self.checkout.parent, capture_output=True, text=True, timeout=10,
        )

    def test_check_from_clean_location_with_spaces(self):
        result = self.launcher("--check")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("MutantPilot launcher 1", result.stdout)
        self.assertIn(ENTRY, result.stdout)
        self.assertFalse((self.checkout / "scripts" / "__pycache__").exists())

    def test_missing_scenario_prevents_launch(self):
        missing = "demo/scenarios/fold-2-budget-25/history-b-100-percent.csv"
        (self.checkout / missing).unlink()
        result = self.launcher("--check")
        self.assertEqual(result.returncode, 1)
        self.assertIn(missing, result.stderr)
        self.assertIn("Restore them", result.stderr)

    def test_workspace_entry_requires_its_assets(self):
        self.assertEqual(check_assets(self.checkout), (ENTRY, len(REQUIRED_ASSETS)))
        self.write_file(WORKSPACE_ENTRY, "workspace fixture")
        with self.assertRaises(ValueError) as error:
            check_assets(self.checkout)
        for asset in WORKSPACE_ASSETS:
            if asset != WORKSPACE_ENTRY:
                self.assertIn(asset, str(error.exception))
        self.add_workspace()
        self.assertEqual(check_assets(self.checkout), (WORKSPACE_ENTRY, len(REQUIRED_ASSETS + WORKSPACE_ASSETS)))

    def test_full_checkout_checks_every_demo_page_script_and_stylesheet(self):
        self.add_workspace()
        for path in (ROOT / "demo").iterdir():
            if path.suffix not in {".html", ".js", ".css"}:
                continue
            asset = path.relative_to(ROOT).as_posix()
            with self.subTest(asset=asset):
                self.write_file(asset, "")
                with self.assertRaises(ValueError) as error:
                    check_assets(self.checkout)
                self.assertIn(asset, str(error.exception))
                self.write_file(asset, "restored")

    def test_optional_study_runner_requires_report_template(self):
        self.write_file("scripts/run_avgfp_study.py", "runner fixture")
        with self.assertRaisesRegex(ValueError, "avgfp-study.html"):
            check_assets(self.checkout)
        self.write_file("scripts/templates/avgfp-study.html", "template fixture")
        self.assertEqual(check_assets(self.checkout)[0], ENTRY)

    def test_occupied_port_reports_an_alternative(self):
        with make_server(self.checkout, 0, ENTRY) as server:
            result = self.launcher("--port", str(server.server_port))
        self.assertEqual(result.returncode, 1)
        self.assertIn("--port 0", result.stderr)

    def test_server_returns_the_entry_and_assets_from_loopback(self):
        self.add_workspace()
        self.write_file("server-only.txt", "not a workspace asset")
        entry, _ = check_assets(self.checkout)
        with make_server(self.checkout, 0, entry) as server:
            self.assertEqual(server.server_address[0], "127.0.0.1")
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            client = build_opener(ProxyHandler({}))
            address = f"http://127.0.0.1:{server.server_port}"
            try:
                with client.open(address + "/", timeout=3) as page:
                    self.assertTrue(page.geturl().endswith("/" + entry))
                    self.assertEqual(page.read(), b"workspace fixture")
                with client.open(address + "/" + ENTRY, timeout=3) as replay:
                    self.assertEqual(replay.read(), b"fixture")
                for name in ("server-only.txt", "demo/scenarios/"):
                    with self.subTest(name=name):
                        with self.assertRaises(HTTPError) as response:
                            client.open(address + "/" + name, timeout=3)
                        self.assertEqual(response.exception.code, 404)
            finally:
                server.shutdown()
                thread.join(timeout=5)
