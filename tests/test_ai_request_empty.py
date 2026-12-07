"""The AI Requests empty state links to tool launches without misrepresenting them as prompts."""
import json
import re
import shutil
import subprocess
import unittest
from pathlib import Path


@unittest.skipUnless(shutil.which("node"), "Node is not installed")
class AiRequestEmptyTests(unittest.TestCase):
    def test_link_retains_relevant_filters_and_explains_scope(self):
        static = Path(__file__).resolve().parents[1] / "gateway/static/admin-monitor.js"
        source = static.read_text(encoding="utf-8")
        self.assertIn("if (reset && !data.items.length) listBox.append(el(", source)
        self.assertIn('class: "plain" }, aiRequestEmpty(st)', source)
        render = re.search(r"\n  (function aiRequestEmpty\(st\) \{\n.*?\n  \})", source, re.S).group(1)
        script = """const SUI={stateBox: o=>o};
const el=(tag, attrs, text)=>({tag, ...attrs, text});
""" + render + """
console.log(JSON.stringify([
  aiRequestEmpty({range:{preset:"30d"}, person:""}),
  aiRequestEmpty({range:{preset:"custom",from:"2026-11-29",to:"2026-12-06"},person:"12",q:"unrelated"})
]));"""
        plain, filtered = json.loads(subprocess.check_output(["node", "-e", script], text=True))
        self.assertIn("through the Swangz gateway", plain["text"])
        self.assertIn("chatting directly on its website is not", plain["text"])
        self.assertEqual(plain["action"]["text"], "See tools opened")
        self.assertEqual(plain["action"]["href"], "#/activity?tab=opens&range=30d")
        self.assertEqual(filtered["action"]["href"],
                         "#/activity?tab=opens&range=custom&from=2026-11-29&to=2026-12-06&person=12")
