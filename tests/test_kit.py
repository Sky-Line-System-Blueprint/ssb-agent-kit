"""Test SSB Agent Kit — không cần server (giả lập HTTP). Chạy: python -m unittest discover -s tests"""
from __future__ import annotations

import io
import json
import os
import shutil
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import ssb  # noqa: E402
import ssb_cite  # noqa: E402
import ssb_config  # noqa: E402
import ssb_mcp_bridge as bridge  # noqa: E402

TOK = "ssbm_" + "a1" * 20
TOK2 = "ssbm_" + "b2" * 20

_SHARED_PATCH = None
_SHARED_HOME: Path | None = None


def setUpModule() -> None:
    # Không bao giờ đọc/ghi ~/.ssb thật của máy chạy test: mọi test thấy một thư mục chung tạm.
    global _SHARED_PATCH, _SHARED_HOME
    _SHARED_HOME = Path(tempfile.mkdtemp(prefix="ssbkit-home-")) / ".ssb"
    _SHARED_PATCH = mock.patch.object(ssb_config, "SHARED_DIR", _SHARED_HOME)
    _SHARED_PATCH.start()


def tearDownModule() -> None:
    if _SHARED_PATCH is not None:
        _SHARED_PATCH.stop()
    if _SHARED_HOME is not None:
        shutil.rmtree(_SHARED_HOME.parent, ignore_errors=True)


def _clear_shared() -> None:
    shutil.rmtree(ssb_config.SHARED_DIR, ignore_errors=True)


class FakeResp:
    def __init__(self, body: bytes):
        self._b = body

    def read(self) -> bytes:
        return self._b

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class TestConfig(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = Path(self.id().replace(".", "_"))
        self.tmpdir = ROOT / "tests" / "_tmp"
        self.tmpdir.mkdir(exist_ok=True)
        self._p = mock.patch.object(ssb_config, "KIT_ROOT", self.tmpdir)
        self._p.start()
        self._env = mock.patch.dict(os.environ, {}, clear=False)
        self._env.start()
        os.environ.pop("SSB_MACHINE_TOKEN", None)
        os.environ.pop("SSB_URL", None)
        _clear_shared()

    def tearDown(self) -> None:
        _clear_shared()
        self._env.stop()
        self._p.stop()
        for f in self.tmpdir.iterdir():
            f.unlink()
        self.tmpdir.rmdir()

    def _tokfile(self, text: str) -> None:
        (self.tmpdir / "machine_token.txt").write_text(text, encoding="utf-8")

    def test_template_only_comments_means_no_token(self) -> None:
        tpl = (ROOT / "machine_token.txt").read_text(encoding="utf-8")
        self.assertNotRegex(tpl, r"ssbm_[0-9a-f]{40}")
        self._tokfile(tpl)
        self.assertEqual(ssb_config.token(), "")
        self.assertIn("chưa có token", ssb_config.token_problem())

    def test_token_extracted_from_noisy_line(self) -> None:
        for noisy in (TOK, f"  {TOK}  ", f"Bearer {TOK}", f'"{TOK}"', f"{TOK} # máy Thảo", f"{TOK}#"):
            self._tokfile("# chú thích\n\n" + noisy + "\n")
            self.assertEqual(ssb_config.token(), TOK, noisy)
            self.assertIsNone(ssb_config.token_problem())

    def test_bad_token_reported(self) -> None:
        self._tokfile("ssbm_0...2ff\n")
        self.assertIn("sai định dạng", ssb_config.token_problem())

    def test_env_overrides(self) -> None:
        self._tokfile("ssbm_" + "0" * 40 + "\n")
        (self.tmpdir / "host.txt").write_text("# x\nhttp://192.0.2.10:8765/\n", encoding="utf-8")
        self.assertEqual(ssb_config.host(), "http://192.0.2.10:8765")
        with mock.patch.dict(os.environ, {"SSB_MACHINE_TOKEN": TOK, "SSB_URL": "http://h:1"}):
            self.assertEqual((ssb_config.token(), ssb_config.host()), (TOK, "http://h:1"))

    def test_default_host(self) -> None:
        self.assertEqual(ssb_config.host(), ssb_config.DEFAULT_HOST)
        self.assertEqual(ssb_config._first_value(ROOT / "host.txt"), ssb_config.DEFAULT_HOST, "host.txt khớp mặc định (VM)")

    def test_shared_beats_local_env_beats_shared(self) -> None:
        other = "ssbm_" + "c3" * 20
        ssb_config.save_shared_token(TOK)
        (self.tmpdir / ssb_config.TOKEN_FILE).write_text(f"{other}\n", encoding="utf-8")
        self.assertEqual((ssb_config.token(), ssb_config.token_source()), (TOK, ssb_config.SHARED_SOURCE))
        with mock.patch.dict(os.environ, {"SSB_MACHINE_TOKEN": TOK2}):
            self.assertEqual(ssb_config.token_source(), "env")
            self.assertEqual(ssb_config.token(), TOK2)

    def test_save_shared_rejects_bad_token_without_echo(self) -> None:
        bad = TOK + "x"
        with self.assertRaises(ValueError) as cm:
            ssb_config.save_shared_token(bad)
        self.assertNotIn(bad, str(cm.exception))
        self.assertFalse(ssb_config.shared_token_path().exists())

    def test_local_file_first_legacy_still_read(self) -> None:
        tok2 = "ssbm_" + "1" * 40
        self._tokfile(f"{tok2}\n")
        self.assertEqual((ssb_config.token(), ssb_config.token_source()), (tok2, "machine_token.txt"))
        (self.tmpdir / "machine_token.local.txt").write_text(f"# riêng máy\n{TOK}\n", encoding="utf-8")
        self.assertEqual((ssb_config.token(), ssb_config.token_source()), (TOK, "machine_token.local.txt"))
        with mock.patch.dict(os.environ, {"SSB_MACHINE_TOKEN": tok2}):
            self.assertEqual(ssb_config.token_source(), "env")

    def test_local_token_file_ignored_by_git(self) -> None:
        self.assertIn("*.local.txt", (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines())

    def test_check_and_bridge_never_print_token(self) -> None:
        with mock.patch.object(ssb_config, "token", return_value=TOK), \
                mock.patch.object(ssb_config, "token_source", return_value="env"), \
                mock.patch.object(ssb, "get", side_effect=OSError("offline")), \
                mock.patch("sys.stdout", new_callable=io.StringIO) as out:
            ssb.main(["check"])
        with mock.patch.object(ssb_config, "token", return_value=TOK), \
                mock.patch.object(ssb_config, "token_source", return_value="env"), \
                mock.patch("sys.stdin", io.StringIO("")), \
                mock.patch("sys.stderr", new_callable=io.StringIO) as err:
            bridge.main()
        for text in (out.getvalue(), err.getvalue()):
            self.assertIn("OK (env)", text)
            self.assertNotIn("ssbm_", text)


class TestBridge(unittest.TestCase):
    def test_request_forwarded_with_bearer_single_line(self) -> None:
        seen: list = []

        def opener(req, timeout=None):
            seen.append(req)
            return FakeResp(b'{"jsonrpc":"2.0","id":7,' + bytes([10]) + b'"result":{}}')

        out = bridge.forward('{"jsonrpc":"2.0","id":7,"method":"tools/list"}', "http://h:8765", TOK, opener=opener)
        self.assertEqual(json.loads(out), {"jsonrpc": "2.0", "id": 7, "result": {}})
        self.assertNotIn(chr(10), out)
        self.assertEqual(seen[0].full_url, "http://h:8765/mcp")
        self.assertEqual(seen[0].get_header("Authorization"), f"Bearer {TOK}")

    def test_notification_silent_and_no_token_no_header(self) -> None:
        seen: list = []
        self.assertIsNone(bridge.forward('{"jsonrpc":"2.0","method":"notifications/initialized"}', "http://h", "", opener=lambda r, timeout=None: (seen.append(r), FakeResp(b""))[1]))
        self.assertIsNone(seen[0].get_header("Authorization"))

    def test_errors(self) -> None:
        def down(req, timeout=None):
            raise OSError("mất mạng")

        e = json.loads(bridge.forward('{"jsonrpc":"2.0","id":3,"method":"x"}', "http://h", TOK, opener=down))
        self.assertEqual((e["id"], e["error"]["code"]), (3, -32603))

        def forbid(req, timeout=None):
            raise urllib.error.HTTPError(req.full_url, 403, "x", {}, io.BytesIO(b""))

        e = json.loads(bridge.forward('{"jsonrpc":"2.0","id":4,"method":"x"}', "http://h", TOK, opener=forbid))
        self.assertIn("python ssb.py setup", e["error"]["message"])
        self.assertEqual(json.loads(bridge.forward("rác", "http://h", TOK))["error"]["code"], -32700)


class TestSetup(unittest.TestCase):
    def setUp(self) -> None:
        self.kit = Path(tempfile.mkdtemp(prefix="ssbkit-kit-"))
        self._kr = mock.patch.object(ssb_config, "KIT_ROOT", self.kit)
        self._kr.start()
        self._env = mock.patch.dict(os.environ, {}, clear=False)
        self._env.start()
        os.environ.pop("SSB_MACHINE_TOKEN", None)
        _clear_shared()

    def tearDown(self) -> None:
        self._env.stop()
        self._kr.stop()
        shutil.rmtree(self.kit, ignore_errors=True)
        _clear_shared()

    def test_setup_copies_local_no_token_in_stdout(self) -> None:
        (self.kit / ssb_config.TOKEN_FILE).write_text(f"{TOK}\n", encoding="utf-8")
        buf = io.StringIO()
        with mock.patch("sys.stdout", buf):
            rc = ssb.main(["setup"])
        self.assertEqual(rc, 0)
        self.assertEqual(ssb_config.shared_token_path().read_text(encoding="utf-8"), f"{TOK}\n")
        out = buf.getvalue()
        self.assertNotIn(TOK, out)
        self.assertIn("đã chép từ machine_token.local.txt", out)

    def test_setup_getpass_paste(self) -> None:
        buf = io.StringIO()
        with mock.patch("getpass.getpass", return_value=f'Bearer "{TOK}"'), mock.patch("sys.stdout", buf):
            rc = ssb.main(["setup"])
        self.assertEqual(rc, 0)
        self.assertEqual(ssb_config.shared_token_path().read_text(encoding="utf-8"), f"{TOK}\n")
        self.assertNotIn(TOK, buf.getvalue())

    def test_setup_invalid_paste(self) -> None:
        with mock.patch("getpass.getpass", return_value="not-a-token"), mock.patch("sys.stdout", io.StringIO()):
            rc = ssb.main(["setup"])
        self.assertEqual(rc, 2)
        self.assertFalse(ssb_config.shared_token_path().exists())

    def test_setup_keeps_shared_replace_overwrites(self) -> None:
        ssb_config.save_shared_token(TOK)
        with mock.patch("getpass.getpass", side_effect=AssertionError("getpass should not run")), \
                mock.patch("sys.stdout", io.StringIO()):
            rc = ssb.main(["setup"])
        self.assertEqual(rc, 0)
        self.assertEqual(ssb_config.shared_token_path().read_text(encoding="utf-8"), f"{TOK}\n")
        with mock.patch("getpass.getpass", return_value=TOK2), mock.patch("sys.stdout", io.StringIO()):
            rc = ssb.main(["setup", "--replace"])
        self.assertEqual(rc, 0)
        self.assertEqual(ssb_config.shared_token_path().read_text(encoding="utf-8"), f"{TOK2}\n")

    def test_setup_prints_mcp_registration(self) -> None:
        (self.kit / ssb_config.TOKEN_FILE).write_text(f"{TOK}\n", encoding="utf-8")
        bridge = (ssb_config.KIT_ROOT / "ssb_mcp_bridge.py").resolve()
        buf = io.StringIO()
        with mock.patch("sys.stdout", buf):
            ssb.main(["setup"])
        out = buf.getvalue()
        self.assertIn(str(bridge), out)
        self.assertIn("--scope user", out)


class TestCli(unittest.TestCase):
    def _run(self, argv, body=b'{"ok": true}'):
        seen: list = []
        buf = io.StringIO()
        with mock.patch.object(ssb_config, "token", return_value=TOK), mock.patch.object(ssb_config, "host", return_value="http://h:8765"), \
             mock.patch("urllib.request.urlopen", side_effect=lambda req, timeout=None: (seen.append(req), FakeResp(body))[1]), \
             mock.patch("sys.stdout", buf):
            rc = ssb.main(argv)
        return rc, seen, buf.getvalue()

    def test_routes(self) -> None:
        cases = {
            ("role", "Giám đốc Ban TCNS"): "/api/v1/resolve/role?label=Gi%C3%A1m+%C4%91%E1%BB%91c+Ban+TCNS",
            ("owner", "Ban A"): "/api/v1/resolve/owner?label=Ban+A",
            ("combo", "GVBM"): "/api/v1/resolve/combo?token=GVBM",
            ("doc", "DOC.TCNS.01"): "/api/v1/docs/DOC.TCNS.01",
            ("form", "BM.TCNS.01"): "/api/v1/forms/BM.TCNS.01",
            ("unit", ""): "/api/v1/units",
            ("rolecat", "VT008"): "/api/v1/roles/VT008",
            ("status", ""): "/api/v1/status",
            ("get", "/api/v1/schema"): "/api/v1/schema",
            ("duties", "VT008"): "/api/v1/f3/roles/VT008/duties",
            ("impact", "VT008"): "/api/v1/f3/roles/VT008/impact",
            ("steps", "QT_TCNS_01"): "/api/v1/f3/steps?f3_id=QT_TCNS_01",
            ("version", "QT_TCNS_01"): "/api/v1/f3/versions/QT_TCNS_01",
            ("functions", ""): "/api/v1/functions",
            ("functions", "DV12"): "/api/v1/functions?owner_unit=DV12",
            ("deferred", ""): "/api/v1/deferred-issues",
            ("flow", ""): "/api/v1/f3/flow",
            ("flow", "QT_TCNS_01"): "/api/v1/f3/flow?f3_id=QT_TCNS_01",
            ("flow-steps", ""): "/api/v1/f3/flow/steps",
            ("flow-steps", "QT_TCNS_01"): "/api/v1/f3/flow/steps?f3_id=QT_TCNS_01",
            ("x-log", ""): "/api/v1/f3/x-log",
            ("x-log", "QT_TCNS_01"): "/api/v1/f3/x-log?f3_id=QT_TCNS_01",
            ("x-pair", ""): "/api/v1/f3/x-pair",
            ("p-sets", ""): "/api/v1/p/sets",
            ("p", "P2026T-001"): "/api/v1/p/items/P2026T-001",
            ("p-role", "VT008"): "/api/v1/p/roles/VT008",
            ("p-report", ""): "/api/v1/p/report",
            ("tasks", ""): "/api/v1/tasks",
            ("task-events", "V-0001"): "/api/v1/tasks/V-0001/events",
            ("task-files", "V-0001"): "/api/v1/tasks/V-0001/files",
        }
        for (cmd, val), path in cases.items():
            rc, seen, _ = self._run([cmd, val] if val else [cmd])
            self.assertEqual(rc, 0, cmd)
            self.assertEqual(seen[0].full_url, "http://h:8765" + path, cmd)
            self.assertEqual(seen[0].get_header("Authorization"), f"Bearer {TOK}")
        rc, seen, _ = self._run(["docs", "quy chế", "--limit", "5"])
        self.assertEqual(seen[0].full_url, "http://h:8765/api/v1/docs?q=quy+ch%E1%BA%BF&limit=5")
        rc, seen, _ = self._run(["steps", "QT_TCNS_01", "--step", "B1"])
        self.assertEqual(seen[0].full_url, "http://h:8765/api/v1/f3/steps?f3_id=QT_TCNS_01&step=B1")
        rc, seen, _ = self._run(["steps", "--form", "BM.TCNS.07"])
        self.assertEqual(seen[0].full_url, "http://h:8765/api/v1/f3/steps?form=BM.TCNS.07")
        rc, seen, _ = self._run(["version", "QT_KTĐBCL_01", "--seq", "1", "--flowchart"])
        self.assertEqual(seen[0].full_url,
                         "http://h:8765/api/v1/f3/versions/QT_KT%C4%90BCL_01?seq=1&flowchart=true")
        rc, seen, _ = self._run(["functions", "DV20", "--level", "f2"])
        self.assertEqual(seen[0].full_url, "http://h:8765/api/v1/functions?owner_unit=DV20&level=f2")
        rc, seen, _ = self._run(["p", "P2026T-001", "--build", "2"])
        self.assertEqual(seen[0].full_url, "http://h:8765/api/v1/p/items/P2026T-001?build=2")
        rc, seen, _ = self._run(["p-role", "VT008", "--ky", "2026T", "--build", "1"])
        self.assertEqual(seen[0].full_url, "http://h:8765/api/v1/p/roles/VT008?ky=2026T&build=1")
        rc, seen, _ = self._run(["p-report", "--ky", "2026T"])
        self.assertEqual(seen[0].full_url, "http://h:8765/api/v1/p/report?ky=2026T")
        rc, seen, _ = self._run(["x-log", "--from", "2026-11-01", "--to", "2026-11-30", "--e", "E2"])
        self.assertEqual(seen[0].full_url, "http://h:8765/api/v1/f3/x-log?from=2026-11-01&to=2026-11-30&e=E2")
        rc, seen, _ = self._run(["x-pair", "--from", "2026-12-01", "--to", "2026-12-31"])
        self.assertEqual(seen[0].full_url, "http://h:8765/api/v1/f3/x-pair?from=2026-12-01&to=2026-12-31")
        rc, seen, _ = self._run(["x-core", "QT_KTĐBCL_06", "--hash", "ab12"])
        self.assertEqual(seen[0].full_url, "http://h:8765/api/v1/f3/x-core?f3_id=QT_KT%C4%90BCL_06&content_hash=ab12")
        rc, seen, _ = self._run(["f3b-signals", "--from", "2026-11-01", "--to", "2026-11-30"])
        self.assertEqual(seen[0].full_url, "http://h:8765/api/v1/f3b/signals?from=2026-11-01&to=2026-11-30")
        rc, seen, _ = self._run(["tasks", "báo cáo", "--status", "nop", "--assignee", "NV_GIA", "--plan", "KH-0001", "--limit", "20"])
        self.assertEqual(seen[0].full_url,
                         "http://h:8765/api/v1/tasks?q=b%C3%A1o+c%C3%A1o&status=nop&assignee=NV_GIA&plan_id=KH-0001&limit=20")

    def test_x_log_gom_du_trang(self) -> None:
        pages = iter([
            b'{"count": 2, "total": 3, "offset": 0, "truncated": true, "next_offset": 2, "rows": [{"e": "E0"}, {"e": "E2"}]}',
            b'{"count": 1, "total": 3, "offset": 2, "truncated": false, "next_offset": null, "rows": [{"e": "E3"}]}',
        ])
        seen: list = []
        buf = io.StringIO()
        with mock.patch.object(ssb_config, "token", return_value=TOK), mock.patch.object(ssb_config, "host", return_value="http://h:8765"), \
             mock.patch("urllib.request.urlopen", side_effect=lambda req, timeout=None: (seen.append(req), FakeResp(next(pages)))[1]), \
             mock.patch("sys.stdout", buf):
            rc = ssb.main(["x-log", "--e", "E2"])
        self.assertEqual(rc, 0)
        self.assertEqual([r.full_url for r in seen], ["http://h:8765/api/v1/f3/x-log?e=E2",
                                                      "http://h:8765/api/v1/f3/x-log?e=E2&offset=2"])
        data = json.loads(buf.getvalue())
        self.assertEqual((data["count"], data["total"], data["truncated"], data["next_offset"]), (3, 3, False, None))
        self.assertEqual([r["e"] for r in data["rows"]], ["E0", "E2", "E3"])

    def test_x_pair_gom_du_trang(self) -> None:
        pages = iter([
            b'{"count": 1, "total": 2, "offset": 0, "truncated": true, "next_offset": 1, "rows": [{"chon": "a"}]}',
            b'{"count": 1, "total": 2, "offset": 1, "truncated": false, "next_offset": null, "rows": [{"chon": "khong_so"}]}',
        ])
        seen: list = []
        buf = io.StringIO()
        with mock.patch.object(ssb_config, "token", return_value=TOK), mock.patch.object(ssb_config, "host", return_value="http://h:8765"),              mock.patch("urllib.request.urlopen", side_effect=lambda req, timeout=None: (seen.append(req), FakeResp(next(pages)))[1]),              mock.patch("sys.stdout", buf):
            rc = ssb.main(["x-pair"])
        self.assertEqual(rc, 0)
        self.assertEqual([r.full_url for r in seen], ["http://h:8765/api/v1/f3/x-pair",
                                                      "http://h:8765/api/v1/f3/x-pair?offset=1"])
        data = json.loads(buf.getvalue())
        self.assertEqual([r["chon"] for r in data["rows"]], ["a", "khong_so"])

    def test_out_writes_utf8_file(self) -> None:
        out = ROOT / "tests" / "_out_flow_steps.json"
        try:
            with mock.patch("sys.stderr", io.StringIO()):
                rc, _, printed = self._run(["flow-steps", "--out", str(out)], body='{"items": [{"title": "Tuyển dụng"}]}'.encode("utf-8"))
            self.assertEqual((rc, printed), (0, ""))
            self.assertEqual(json.loads(out.read_text(encoding="utf-8")), {"items": [{"title": "Tuyển dụng"}]})
        finally:
            out.unlink(missing_ok=True)

    def test_missing_value(self) -> None:
        with mock.patch("sys.stderr", io.StringIO()):
            self.assertEqual(ssb.main(["role"]), 2)
            self.assertEqual(ssb.main(["f3b-signals"]), 2)
            self.assertEqual(ssb.main(["duties"]), 2)
            self.assertEqual(ssb.main(["steps"]), 2)
            self.assertEqual(ssb.main(["p"]), 2)
            self.assertEqual(ssb.main(["p-role"]), 2)
            self.assertEqual(ssb.main(["task-events"]), 2)
            self.assertEqual(ssb.main(["task-files"]), 2)
            self.assertEqual(ssb.main(["version"]), 2)
            self.assertEqual(ssb.main(["x-core", "QT_TCNS_01"]), 2)
            self.assertEqual(ssb.main(["x-core", "--hash", "ab12"]), 2)


SSB_DATA = {
    "/api/v1/roles/VT008": {"VT008": {"role_title": "Giám đốc Ban Tổ chức - Nhân sự", "rank": "R3"}},
    "/api/v1/units/DV12": {"DV12": {"unit_title": "Ban Tổ chức - Nhân sự"}},
    "/api/v1/docs/DOC.TCNS.01": {"doc_id": "DOC.TCNS.01", "title": "Nội quy lao động", "status": "issued"},
    "/api/v1/forms/BM.TCNS.07": {"bm_id": "BM.TCNS.07", "title": "Phiếu đề nghị tuyển dụng"},
    "/api/v1/f3/versions/QT_TCNS_01": {"f3_id": "QT_TCNS_01", "core": {"steps": [
        {"id": "B1", "name": "Lập phiếu đề nghị tuyển dụng gửi Ban"},
        {"id": "B2", "name": "Giám đốc Ban duyệt đề nghị"}]}},
    "/api/v1/functions": {"f0": [], "f1": [], "f2": [{"id": "F2.12.01", "name": "Lập kế hoạch tuyển dụng năm"}]},
}


def fake_get(path: str, params=None):
    if path in SSB_DATA:
        return SSB_DATA[path]
    raise urllib.error.HTTPError(path, 404, "not found", {}, io.BytesIO(b""))


class TestCiteCheck(unittest.TestCase):
    def _why(self, loai, ma, trich=""):
        return ssb_cite.check_one({"loai": loai, "ma": ma, "trich": trich}, ssb_cite.Source(fake_get))

    def test_copy_of_ssb_function(self) -> None:
        self.assertIn("SSB scripts/cite_check.py", (ROOT / "cite_check.py").read_text(encoding="utf-8").splitlines()[0])

    def test_extract_last_block(self) -> None:
        text = "Trả lời…\n```json\n{\"x\": 1}\n```\nthêm\n```json\n{\"can_cu\": [{\"loai\": \"VT\", \"ma\": \"VT008\"}, 5]}\n```\n"
        self.assertEqual(ssb_cite.extract_cites(text), [{"loai": "VT", "ma": "VT008"}, {}])
        self.assertEqual(ssb_cite.extract_cites("```json\n[{\"ma\": \"DV12\"}]\n```"), [{"ma": "DV12"}])
        self.assertIsNone(ssb_cite.extract_cites("không có khối"))
        self.assertIsNone(ssb_cite.extract_cites("```json\n{hỏng\n```"))
        self.assertEqual(ssb_cite.extract_cites('{"can_cu": []}', whole_json=True), [])

    def test_code_and_quote(self) -> None:
        self.assertIsNone(self._why("VT", "VT008"))
        self.assertIsNone(self._why("vt", "VT008", "Giám đốc Ban Tổ chức nhân sự"))  # gập dấu câu
        self.assertIsNone(self._why("VT", "VT008|CS1"), "vị trí cơ sở → vị trí mẫu")
        self.assertIn("không thấy nguyên văn", self._why("VT", "VT008", "Giám đốc Ban Tài chính"))
        self.assertIn("không có trong SSB", self._why("VT", "VT999"))
        self.assertIsNone(self._why("DV", "DV12", "Ban Tổ chức - Nhân sự"))
        self.assertIsNone(self._why("BM", "BM.TCNS.07", "Phiếu đề nghị tuyển dụng"))
        self.assertIsNone(self._why("F2", "F2.12.01", "kế hoạch tuyển dụng năm"))
        self.assertIn("không có", self._why("F2", "F2.99.01"))

    def test_bracket_text_must_be_verbatim(self) -> None:
        for q in ("Giám đốc Ban […] nhân sự", "Giám đốc Ban [...] Tổ chức - Nhân sự"):
            self.assertIsNone(self._why("VT", "VT008", q), q)
        for q in ("Giám đốc Ban [bịa thêm] Tổ chức - Nhân sự", "Giám đốc Ban Tổ chức - Nhân sự [1]"):
            self.assertIn("không thấy nguyên văn", self._why("VT", "VT008", q) or "", q)

    def test_f3_step(self) -> None:
        self.assertIsNone(self._why("F3", "QT_TCNS_01"))
        self.assertIsNone(self._why("F3", "QT_TCNS_01|B2", "Giám đốc Ban duyệt đề nghị"))
        self.assertIn("không thấy nguyên văn", self._why("F3", "QT_TCNS_01|B1", "Giám đốc Ban duyệt đề nghị"))
        self.assertIn("bước «QT_TCNS_01|B9» không có", self._why("F3", "QT_TCNS_01|B9"))
        self.assertIn("không có trong SSB", self._why("F3", "QT_XX_01|B1"))

    def test_doc_not_yet_checkable_and_bad_input(self) -> None:
        why = self._why("DOC", "DOC.TCNS.01", "Nội quy lao động")
        self.assertIn("chưa có chữ", why)
        self.assertIn("ADR-084", why)
        self.assertIn("lệnh chưa kiểm", self._why("CD", "CD001"))
        self.assertEqual(self._why("VT", ""), "thiếu mã")

    def test_cli_dir_report(self) -> None:
        d = ROOT / "tests" / "_cite"
        d.mkdir(exist_ok=True)
        try:
            (d / "a.md").write_text('Trả lời.\n```json\n{"can_cu": [{"loai": "VT", "ma": "VT008", "trich": "Giám đốc Ban Tổ chức"},'
                                    ' {"loai": "VT", "ma": "VT999"}]}\n```\n', encoding="utf-8")
            (d / "b.json").write_text('[{"loai": "F3", "ma": "QT_TCNS_01|B1"}]', encoding="utf-8")
            (d / "c.md").write_text("Không có khối.", encoding="utf-8")
            (d / "bo_qua.yaml").write_text("x: 1", encoding="utf-8")
            buf = io.StringIO()
            with mock.patch.object(ssb, "get", side_effect=fake_get), mock.patch("sys.stdout", buf):
                self.assertEqual(ssb.main(["cite-check", str(d)]), 0)
            out = json.loads(buf.getvalue())
            self.assertFalse(out["calibrated"])
            self.assertEqual(out["tong"], {"cau_tra_loi": 3, "khong_co_khoi": 1, "n": 3, "dat": 2, "pct": 66.7})
            self.assertEqual(out["theo_loai"]["VT"], {"n": 2, "dat": 1, "pct": 50.0})
            a = next(x for x in out["cau_tra_loi"] if x["file"].endswith("a.md"))
            self.assertEqual([(b["i"], b["ma"]) for b in a["khong_dat"]], [(2, "VT999")])
        finally:
            for f in d.iterdir():
                f.unlink()
            d.rmdir()

    def test_cli_errors(self) -> None:
        with mock.patch("sys.stderr", io.StringIO()):
            self.assertEqual(ssb.main(["cite-check"]), 2)
            self.assertEqual(ssb.main(["cite-check", str(ROOT / "tests" / "khong_co.md")]), 2)

        def boom(path, params=None):
            raise urllib.error.HTTPError(path, 403, "x", {}, io.BytesIO(b"chi danh cho"))

        f = ROOT / "tests" / "_cite_one.md"
        f.write_text('```json\n[{"loai": "VT", "ma": "VT008"}]\n```', encoding="utf-8")
        try:
            with mock.patch.object(ssb, "get", side_effect=boom), mock.patch("sys.stderr", io.StringIO()) as err:
                self.assertEqual(ssb.main(["cite-check", str(f)]), 3)
            self.assertIn("HTTP 403", err.getvalue())
        finally:
            f.unlink()


class TestConfigFiles(unittest.TestCase):
    def test_mcp_json_no_secret_points_to_bridge(self) -> None:
        for rel in (".cursor/mcp.json", ".mcp.json"):
            cfg = json.loads((ROOT / rel).read_text(encoding="utf-8"))
            self.assertEqual(cfg["mcpServers"]["ssb"]["args"], ["ssb_mcp_bridge.py"], rel)
            self.assertNotIn("ssbm_", json.dumps(cfg))
        self.assertTrue((ROOT / ".claude/skills/ssb-lookup/SKILL.md").is_file())


if __name__ == "__main__":
    unittest.main()
