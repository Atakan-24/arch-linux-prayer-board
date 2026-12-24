"""Checks the Desert Matrix MCP server without a display: protocol, path limits, backups.

Run: python3 -m unittest tests.test_desktop_mcp
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

DESKTOP = Path(__file__).resolve().parents[1] / "desktop"


class Server(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        home = Path(self.folder.name)
        share = home / ".local/share/desert-matrix"
        share.parent.mkdir(parents=True)
        share.symlink_to(DESKTOP)
        self.config = home / ".config/desert-matrix"
        self.config.mkdir(parents=True)
        (home / "secret.txt").write_text("secret")
        env = {**os.environ, "HOME": str(home), "XDG_RUNTIME_DIR": str(home), "PATH": "/nonexistent"}
        self.server = subprocess.Popen([sys.executable, "-B", str(DESKTOP / "mcp/server.py")], text=True, env=env,
                                       stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        self.count = 0

    def tearDown(self):
        self.server.stdin.close()
        self.assertEqual(self.server.wait(10), 0)
        self.server.stdout.close()
        self.folder.cleanup()

    def raw(self, line):
        self.server.stdin.write(line + "\n")
        self.server.stdin.flush()
        return json.loads(self.server.stdout.readline())

    def rpc(self, method, **params):
        self.count += 1
        reply = self.raw(json.dumps({"jsonrpc": "2.0", "id": self.count, "method": method, "params": params}))
        self.assertEqual(reply["id"], self.count)
        return reply

    def tool(self, tool_name, **arguments):
        result = self.rpc("tools/call", name=tool_name, arguments=arguments)["result"]
        return result["isError"], result["content"][0]["text"]

    def test_protocol(self):
        hello = self.rpc("initialize", protocolVersion="2025-06-18")["result"]
        self.assertEqual(hello["protocolVersion"], "2025-06-18")
        for tool in self.rpc("tools/list")["result"]["tools"]:
            self.assertLessEqual(set(tool["inputSchema"]["required"]), set(tool["inputSchema"]["properties"]))
        self.assertEqual(self.rpc("no/such")["error"]["code"], -32601)
        self.assertEqual(self.raw("broken")["error"]["code"], -32700)
        self.assertEqual(self.rpc("ping")["result"], {})

    def test_paths_stay_inside(self):
        (self.config / "link.txt").symlink_to(self.config.parents[1] / "secret.txt")
        for path in ("config/../../secret.txt", "deck/../../../../etc/passwd", "config//etc/hostname", "/etc/hostname",
                     "config/link.txt", "home/secret.txt", "config"):
            failed, text = self.tool("read_file", path=path)
            self.assertTrue(failed, path)
            self.assertNotIn("secret\n", text)
        self.assertTrue(self.tool("write_file", path="config/../../evil.txt", content="x")[0])

    def test_write_backup_restore(self):
        self.assertFalse(self.tool("write_file", path="config/note.json", content='{"a": 1}')[0])
        self.assertFalse(self.tool("edit_file", path="config/note.json", old="1", new="2")[0])
        self.assertTrue(self.tool("edit_file", path="config/note.json", old='"a"', new="a")[0])
        self.assertEqual(json.loads((self.config / "note.json").read_text()), {"a": 2})
        self.assertFalse(self.tool("restore_file", path="config/note.json")[0])
        self.assertEqual(json.loads((self.config / "note.json").read_text()), {"a": 1})

    def test_settings_are_checked(self):
        for bad in ({"color": "pink"}, {"fps": 900}, {"fps": True}, {"background": "nope"}, {"unknown": 1}, {}):
            self.assertTrue(self.tool("set_options", **bad)[0], bad)
        self.assertFalse(self.tool("set_options", color="green", transition="gate")[0])
        self.assertEqual(json.loads((self.config / "scene.json").read_text())["color"], "green")
        self.assertFalse(self.tool("create_theme", name="ocean", main="#4fd1c5", bright="#e6fffa", dim="#2c7a7b")[0])
        self.assertTrue(self.tool("create_theme", name="gold", main="#4fd1c5", bright="#e6fffa", dim="#2c7a7b")[0])


if __name__ == "__main__":
    unittest.main()
