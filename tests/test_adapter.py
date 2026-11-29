"""Offline tests: never start a game, inject live input or touch the user's desktop."""
import contextlib
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch, MagicMock
from hoi4_background_coop.config import validate


class ConfigTests(unittest.TestCase):
    def test_reject_system_desktop_and_non_game_executable(self):
        for data in [{"client_exe":"hoi4.exe","desktop":"Default"},
                     {"client_exe":"other.exe"},
                     {"client_exe":"hoi4.exe","desktop":"WinSta0\\Default"}]:
            with self.subTest(data=data), self.assertRaises(ValueError):
                validate(data)

    def test_relative_executable_resolves_against_config_directory(self):
        base=Path.cwd()/"runtime"
        result=validate({"client_exe":"agent/game/hoi4.exe"},base)
        self.assertEqual(Path(result["client_exe"]), (base/"agent/game/hoi4.exe").resolve())


class ProtocolTests(unittest.TestCase):
    def test_stdio_discovery_exports_only_gui_tools(self):
        messages=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{
            "protocolVersion":"2025-06-18","capabilities":{},
            "clientInfo":{"name":"offline-test","version":"0.1"}}},
            {"jsonrpc":"2.0","method":"notifications/initialized"},
            {"jsonrpc":"2.0","id":2,"method":"tools/list"}]
        result=subprocess.run([sys.executable,"-m","hoi4_background_coop","serve"],
            input="\n".join(map(json.dumps,messages))+"\n",capture_output=True,
            text=True,encoding="utf-8",timeout=30,check=True)
        replies=[json.loads(line) for line in result.stdout.splitlines()]
        tools=next(x for x in replies if x.get("id")==2)["result"]["tools"]
        self.assertEqual({t["name"] for t in tools},
            {"status","launch","close","view","click","drag","scroll","type_text","key","sequence"})
        typing=next(t for t in tools if t["name"]=="type_text")
        self.assertIn("replace",typing["inputSchema"]["properties"])


@unittest.skipUnless(sys.platform=="win32","Native adapter is Windows-only")
class NativeTests(unittest.TestCase):
    def test_process_binding_ignores_other_game_copy(self):
        from hoi4_background_coop import backend as native
        own=Path("agent/game/hoi4.exe").resolve()
        with patch.object(native,"EXE",own), patch.object(native.winapi,"hoi4_processes",
                return_value=[(10,str(Path("human/game/hoi4.exe").resolve())),(20,str(own))]):
            self.assertEqual(native.instance_pid(),20)

    def test_drag_failure_releases_button_and_restores_private_window(self):
        from hoi4_background_coop import backend as native
        calls=[]
        def post(hwnd,message,wparam,lparam):
            calls.append(message)
            if message==native.win32con.WM_MOUSEMOVE and wparam:
                raise RuntimeError("simulated mid-drag failure")
        with patch.object(native,"private_thread_desktop",contextlib.nullcontext), \
             patch.object(native,"game_window",return_value=1), \
             patch.object(native.win32gui,"GetWindowRect",return_value=(100,100,1200,780)), \
             patch.object(native.win32gui,"GetClientRect",return_value=(0,0,1100,680)), \
             patch.object(native.win32gui,"ScreenToClient",side_effect=lambda h,p:(p[0]-100,p[1]-100)), \
             patch.object(native.win32gui,"SetWindowPos") as position, \
             patch.object(native.win32gui,"PostMessage",side_effect=post), \
             patch.object(native.time,"sleep"):
            with self.assertRaisesRegex(RuntimeError,"mid-drag"):
                native.pointer([(20,20),(80,80)],"left")
            self.assertIn(native.win32con.WM_LBUTTONUP,calls)
            self.assertEqual(position.call_args.args[2:4],(100,100))

    def test_batch_stops_on_replaced_game_process(self):
        from hoi4_background_coop import server as app
        native=MagicMock()
        native.mutex.return_value=contextlib.nullcontext()
        native.instance_pid.side_effect=[20,20,21]
        native.click.return_value={"submitted":True,"confirmed":False}
        with patch.object(app,"_backend",native):
            result=app.sequence([{"x":10,"y":10},{"x":20,"y":20}])
        self.assertEqual(result["failed_step"],2)
        self.assertEqual(native.click.call_count,1)


if __name__=="__main__":
    unittest.main()
