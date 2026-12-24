"""Danh sách thư mục được dùng token (`~/.ssb/allowed_roots`, #19). Không đụng thư mục cấu hình thật, không ra mạng ngoài."""
from __future__ import annotations

import ast
import contextlib
import http.server
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unicodedata
import unittest
from pathlib import Path, PurePosixPath, PureWindowsPath
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import ssb  # noqa: E402
import ssb_config  # noqa: E402
import ssb_mcp_bridge as bridge  # noqa: E402

TOK = "ssbm_" + "a1" * 20
REQUEST = '{"jsonrpc":"2.0","id":1,"method":"tools/list"}\n'


class Sandbox(unittest.TestCase):
    """Nhà tạm có `.ssb`, một thư mục được phép và một thư mục ngoài; trả lại thư mục đang đứng khi xong."""

    def setUp(self) -> None:
        self.base = Path(tempfile.mkdtemp(prefix="ssbkit-roots-")).resolve()
        self.addCleanup(shutil.rmtree, self.base, ignore_errors=True)
        self.home, self.inside, self.outside = self.base / "home", self.base / "work", self.base / "work_other"
        for d in (self.home / ".ssb", self.inside / "sub", self.outside, self.base / "kit"):
            d.mkdir(parents=True)
        self.list_file = self.home / ".ssb" / ssb_config.ALLOWED_ROOTS_NAME
        for p in (mock.patch.object(ssb_config, "SHARED_DIR", self.home / ".ssb"),
                  mock.patch.object(ssb_config, "KIT_ROOT", self.base / "kit"),
                  mock.patch.dict(os.environ, {"SSB_URL": "http://h:1"})):
            p.start()
            self.addCleanup(p.stop)
        os.environ.pop("SSB_MACHINE_TOKEN", None)
        self.addCleanup(os.chdir, os.getcwd())
        ssb_config.save_shared_token(TOK)

    def allow(self, *lines: object) -> None:
        self.list_file.write_text("".join(f"{x}\n" for x in lines), encoding="utf-8")

    def assert_denied(self, needle: str = "") -> None:
        for call in (ssb_config.token, ssb_config.token_source, ssb_config.token_problem):
            with contextlib.redirect_stderr(io.StringIO()) as err, self.assertRaises(ssb_config.TokenNotAllowed) as cm:
                call()
            self.assertEqual(cm.exception.code, ssb_config.EXIT_NOT_ALLOWED)
            self.assertIn("không dùng token", err.getvalue())
            self.assertIn(needle, err.getvalue())
            self.assertNotIn("ssbm_", err.getvalue())


class TestRule(Sandbox):
    def test_no_list_means_no_limit(self) -> None:
        os.chdir(self.outside)
        self.assertIsNone(ssb_config.allowed_roots())
        self.assertEqual((ssb_config.token(), ssb_config.token_source()), (TOK, ssb_config.SHARED_SOURCE))

    def test_inside_and_outside(self) -> None:
        self.allow("# chỉ chỗ này", "", self.inside)
        for d in (self.inside, self.inside / "sub"):
            os.chdir(d)
            self.assertEqual(ssb_config.token(), TOK)
        for d in (self.outside, self.base):  # tên bắt đầu giống nhau; thư mục cha
            os.chdir(d)
            self.assert_denied("không nằm trong danh sách")

    def test_every_source_is_gated(self) -> None:
        self.allow(self.inside)
        os.chdir(self.outside)
        with mock.patch.dict(os.environ, {"SSB_MACHINE_TOKEN": TOK}):
            self.assert_denied()
        ssb_config.shared_token_path().unlink()
        for name in (ssb_config.TOKEN_FILE, ssb_config.LEGACY_TOKEN_FILE):
            f = self.base / "kit" / name
            f.write_text(TOK, encoding="utf-8")
            self.assert_denied()
            f.unlink()

    def test_denied_never_opens_token_file(self) -> None:
        self.allow(self.inside)
        os.chdir(self.outside)
        with mock.patch.object(ssb_config, "_first_value", side_effect=AssertionError("đã đọc tệp token")):
            self.assert_denied()

    def test_symlink_resolved_both_ways(self) -> None:
        into, out = self.base / "link_in", self.inside / "link_out"
        try:
            into.symlink_to(self.inside, target_is_directory=True)
            out.symlink_to(self.outside, target_is_directory=True)
        except OSError:
            self.skipTest("máy không cho tạo liên kết")
        self.allow(self.inside)
        os.chdir(into)
        self.assertEqual(ssb_config.token(), TOK)
        os.chdir(out)  # đường dẫn trông như ở trong, thật ra ở ngoài
        self.assert_denied()
        self.allow(into)
        os.chdir(self.inside)
        self.assertEqual(ssb_config.token(), TOK)

    def test_component_boundary_and_windows_case(self) -> None:
        win, posix = PureWindowsPath, PurePosixPath
        self.assertTrue(ssb_config.is_under(win(r"d:\WORK\Kho\con"), win(r"D:\work\kho")))
        self.assertTrue(ssb_config.is_under(win("D:/work"), win("d:\\Work\\")))
        self.assertFalse(ssb_config.is_under(win(r"D:\work2"), win(r"D:\work")))
        self.assertFalse(ssb_config.is_under(win(r"E:\work"), win(r"D:\work")))
        self.assertTrue(ssb_config.is_under(posix("/a/b/c"), posix("/a/b")))
        for other in ("/a/bc", "/a", "/A/b"):
            self.assertFalse(ssb_config.is_under(posix(other), posix("/a/b")), other)

    @unittest.skipUnless(sys.platform == "darwin", "chỉ macOS coi hai cách mã hóa dấu là một tên")
    def test_macos_vietnamese_name(self) -> None:
        d = self.base / unicodedata.normalize("NFD", "Dự án")
        d.mkdir()
        self.allow(self.base / unicodedata.normalize("NFC", "Dự án"))
        os.chdir(d)
        self.assertEqual(ssb_config.token(), TOK)

    def test_home_shorthand(self) -> None:
        (self.home / "x").mkdir()
        self.allow("~/x")
        os.chdir(self.home / "x")
        with mock.patch.dict(os.environ, {"HOME": str(self.home), "USERPROFILE": str(self.home)}):
            self.assertEqual(ssb_config.token(), TOK)


class TestBrokenList(Sandbox):
    def setUp(self) -> None:
        super().setUp()
        os.chdir(self.inside)

    def test_bad_content(self) -> None:
        good = str(self.inside).encode()
        cases = {
            "rỗng": b"", "chỉ chú thích": b"# x\n\n", "tương đối": good + b"\nwork\n", "có nháy": b'"' + good + b'"\n',
            "UTF-16": "\ufeff".encode("utf-16-le") + str(self.inside).encode("utf-16-le"),
            "UTF-16 không BOM": str(self.inside).encode("utf-16-le"), "không phải UTF-8": good + b"\n\xff\xfe\n",
        }
        for name, raw in cases.items():
            with self.subTest(name):
                self.list_file.write_bytes(raw)
                self.assert_denied("hỏng")

    def test_bom_accepted(self) -> None:
        self.list_file.write_text(f"{self.inside}\n", encoding="utf-8-sig")
        self.assertEqual(ssb_config.token(), TOK)

    def test_unreadable(self) -> None:
        self.allow(self.inside)
        with mock.patch.object(Path, "read_text", side_effect=PermissionError("x")):
            self.assert_denied("PermissionError")
        with mock.patch.object(ssb_config, "_list_exists", side_effect=PermissionError("x")):
            self.assert_denied("PermissionError")
        self.list_file.unlink()
        self.list_file.mkdir()
        self.assert_denied("hỏng")

    def test_dangling_link(self) -> None:
        try:
            self.list_file.symlink_to(self.base / "khong_co")
        except OSError:
            self.skipTest("máy không cho tạo liên kết")
        self.assert_denied("hỏng")

    def test_txt_suffix(self) -> None:
        self.list_file.with_name(ssb_config.ALLOWED_ROOTS_NAME + ".txt").write_text(f"{self.inside}\n", encoding="utf-8")
        self.assert_denied("đuôi .txt")

    def test_cwd_unknown(self) -> None:
        self.allow(self.inside)
        with mock.patch.object(ssb_config.Path, "cwd", side_effect=FileNotFoundError("x")):
            self.assert_denied("không xác định được")


class TestEveryReader(Sandbox):
    def test_single_read_point(self) -> None:
        """Biến môi trường và ba tệp token chỉ được đọc trong `_token_raw`, sau phép kiểm."""
        for name in ("ssb.py", "ssb_cite.py", "cite_check.py", "ssb_mcp_bridge.py"):
            text = (ROOT / name).read_text(encoding="utf-8")
            for s in ("SSB_MACHINE_TOKEN", "_first_value", "_token_raw", "os.environ", "getenv"):
                self.assertNotIn(s, text, f"{name} tự đọc token")
        tree = ast.parse((ROOT / "ssb_config.py").read_text(encoding="utf-8"))
        readers = {f.name for f in tree.body if isinstance(f, ast.FunctionDef)
                   for n in ast.walk(f)
                   if (isinstance(n, ast.Constant) and n.value == "SSB_MACHINE_TOKEN")
                   or (isinstance(n, ast.Call) and getattr(n.func, "id", "") in ("_first_value", "shared_token_path"))}
        self.assertEqual(readers, {"_token_raw", "host", "save_shared_token"})  # host: host.txt; save: chỉ ghi
        first = next(f for f in tree.body if isinstance(f, ast.FunctionDef) and f.name == "_token_raw").body[1]
        self.assertIn("access_problem", ast.unparse(first))

    def test_every_command_denied(self) -> None:
        self.allow(self.inside)
        answer = self.outside / "a.json"
        answer.write_text('{"can_cu": [{"loai": "VT", "ma": "VT008", "trich": "x"}]}', encoding="utf-8")
        os.chdir(self.outside)
        extra = {"steps": ["QT_X"], "f3b-signals": ["--from", "2026-01-01"], "x-core": ["QT_X", "--hash", "ab"],
                 "cite-check": [str(answer)], "get": ["/api/v1"], "setup": ["--replace"], "check": []}
        for cmd in ("check", "setup", "cite-check", *ssb.ROUTES):
            with self.subTest(cmd), contextlib.redirect_stdout(io.StringIO()) as out, \
                    contextlib.redirect_stderr(io.StringIO()) as err, \
                    mock.patch("urllib.request.urlopen", side_effect=AssertionError("đã gọi mạng")), \
                    mock.patch("getpass.getpass", side_effect=AssertionError("đã hỏi token")):
                with self.assertRaises(SystemExit) as cm:
                    ssb.main([cmd, *extra.get(cmd, ["X"])])
                self.assertEqual(cm.exception.code, 4)
                self.assertIn("không nằm trong danh sách", err.getvalue())
                self.assertNotIn("ssbm_", out.getvalue() + err.getvalue())

    def test_check_shows_list_only_when_set(self) -> None:
        def check() -> str:
            with contextlib.redirect_stdout(io.StringIO()) as out, mock.patch.object(ssb, "get", side_effect=OSError("x")):
                ssb.main(["check"])
            return out.getvalue()

        os.chdir(self.inside)
        self.assertNotIn("allowed_roots", check())
        self.allow(self.inside, self.base / "khong_co")
        text = check()
        self.assertIn(f"  {self.inside}\n", text)
        self.assertIn("(không có thư mục này)", text)
        self.assertNotIn("ssbm_", text)

    def test_bridge_stops_when_list_changes(self) -> None:
        """Cầu nối đọc token một lần lúc bật; danh sách đặt sau đó vẫn phải chặn được yêu cầu kế tiếp."""
        os.chdir(self.outside)
        sent: list[str] = []

        def lines():
            yield REQUEST
            self.allow(self.inside)
            yield '{"jsonrpc":"2.0","id":2,"method":"tools/list"}\n'
            raise AssertionError("cầu nối còn đọc tiếp sau khi bị chặn")

        with mock.patch("sys.stdin", lines()), contextlib.redirect_stdout(io.StringIO()) as out, \
                contextlib.redirect_stderr(io.StringIO()), \
                mock.patch.object(bridge, "forward", side_effect=lambda ln, *a: sent.append(ln) or "{}"):
            self.assertEqual(bridge.main(), 4)
        self.assertEqual(sent, [REQUEST.strip()])
        err = json.loads(out.getvalue().splitlines()[1])
        self.assertEqual(err["id"], 2)
        self.assertIn("không dùng token", err["error"]["message"])


class TestRealProcess(Sandbox):
    """Chạy thật từng cửa trong tiến trình con, với nhà tạm và máy chủ giả trên máy này."""

    def setUp(self) -> None:
        super().setUp()
        self.seen: list[str | None] = []
        seen = self.seen

        class Handler(http.server.BaseHTTPRequestHandler):
            def _answer(self) -> None:
                self.rfile.read(int(self.headers.get("Content-Length") or 0))
                seen.append(self.headers.get("Authorization"))
                body = b'{"jsonrpc":"2.0","id":1,"result":{}}'
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            do_GET = do_POST = _answer

            def log_message(self, *a) -> None:
                pass

        srv = http.server.HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        # Token giả đặt ở biến môi trường (ưu tiên cao nhất) nên không bao giờ chạm tệp token cạnh kit thật
        self.child_vars = {
            **os.environ, "HOME": str(self.home), "USERPROFILE": str(self.home), "SSB_MACHINE_TOKEN": TOK,
            "SSB_URL": f"http://127.0.0.1:{srv.server_address[1]}", "NO_PROXY": "127.0.0.1", "PYTHONUTF8": "1",
        }

    def run_in(self, cwd: Path, *argv: str) -> tuple[int, str, str]:
        r = subprocess.run([sys.executable, str(ROOT / argv[0]), *argv[1:]], cwd=cwd, env=self.child_vars, input=REQUEST,
                           capture_output=True, encoding="utf-8", timeout=60)
        self.assertNotIn("ssbm_", r.stdout + r.stderr)
        return r.returncode, r.stdout, r.stderr

    def test_cli_and_bridge(self) -> None:
        for argv in (("ssb.py", "status"), ("ssb_mcp_bridge.py",)):
            with self.subTest(argv[0]):
                self.seen.clear()
                self.list_file.unlink(missing_ok=True)
                self.assertEqual(self.run_in(self.outside, *argv)[0], 0)  # không có danh sách: như cũ
                self.allow(self.inside)
                self.assertEqual(self.run_in(self.inside / "sub", *argv)[0], 0)
                self.assertEqual(self.seen, [f"Bearer {TOK}"] * 2)
                # đứng trong thư mục kit cũng không được miễn
                for cwd in (self.outside, ROOT):
                    rc, out, err = self.run_in(cwd, *argv)
                    self.assertEqual((rc, out), (4, ""))
                    self.assertIn("không nằm trong danh sách", err)
                self.assertEqual(len(self.seen), 2)


if __name__ == "__main__":
    unittest.main()
