#!/usr/bin/env python3
"""Claude Code hook entry: UTF-8 over the pipes even with an ANSI code page (#90, #91).

The DSH bridge got the same treatment in #91.  The hook path has the same shape:
Claude Code writes UTF-8 hook JSON to stdin and reads UTF-8 context from stdout,
while a Python started with cp936 would decode and encode in GBK instead.
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOOK = os.path.join(ROOT, "core", "probe_hook.py")


class HookEncodingTest(unittest.TestCase):
    def test_utf8_stdin_stdout_with_an_ansi_code_page(self):
        marker = "中文🙂"
        with tempfile.TemporaryDirectory(prefix="crop-stdio-") as data:
            env = dict(os.environ, HOME=data, KIT_DATA_DIR=data, KIT_SHARED_HOME=data,
                       KIT_HOST="test", PYTHONIOENCODING="cp936", PYTHONUTF8="0")

            def run(mode, payload):
                return subprocess.run(
                    [sys.executable, HOOK, mode],
                    input=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                    capture_output=True, env=env, check=True, timeout=10,
                )

            # stdin: the prompt reaches the event log byte-for-byte, not as GBK mojibake.
            run("user-prompt-submit", {"session_id": "s-stdio", "cwd": data, "prompt": marker})
            with open(os.path.join(data, "events.jsonl"), encoding="utf-8") as handle:
                events = [json.loads(line) for line in handle if line.strip()]
            prompts = [event for event in events if event.get("ev") == "prompt"]
            self.assertEqual(prompts[-1]["snippet"], marker)

            # stdout: the static Chinese hint is UTF-8, not the local code page.
            result = run("session-start", {"session_id": "s-stdio", "cwd": data})
            self.assertIn("本机当前没有进行中的工作", result.stdout.decode("utf-8"))


if __name__ == "__main__":
    unittest.main()
