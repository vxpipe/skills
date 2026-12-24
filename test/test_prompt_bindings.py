"""Portable prompt helper contract. No Vxpipe installation or credentials."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "skills/vxpipe-flow-editor/scripts/bind_prompt.py"


def render(parts):
    return subprocess.run([sys.executable, str(SCRIPT)], input=json.dumps(parts),
                          text=True, capture_output=True, check=False)


class PromptTest(unittest.TestCase):
    def test_selected_occurrences_have_exact_byte_ranges(self):
        action = {"kind": "tool", "text": "@tool:transfer", "tool_ref": "transfer",
                  "target": {"type": "participant_transfer"}}
        agent = {"kind": "participant", "text": "@participant:p5",
                 "syntax": "qualified", "participant_ref": "p5"}
        variable = {"kind": "variable", "text": "{{case.status}}",
                    "section": "case", "field": "status"}
        result = render(["Café ☕ `@tool:transfer` ", action, " → ", agent, " ",
                         variable, ". Again ", action, "."])
        self.assertEqual(result.returncode, 0, result.stderr)
        output = json.loads(result.stdout)
        self.assertEqual(output["prompt"], "Café ☕ `@tool:transfer` @tool:transfer → @participant:p5 {{case.status}}. Again @tool:transfer.")
        raw = output["prompt"].encode()
        self.assertEqual(len(output["prompt_mentions"]), 4)
        for mention, expected in zip(output["prompt_mentions"], [action, agent, variable, action]):
            mention = mention.copy()
            start, end = mention.pop("start"), mention.pop("end")
            self.assertEqual(raw[start:end].decode(), expected["text"])
            self.assertEqual(mention, expected)
        self.assertEqual(output["prompt_mentions"][0]["start"], len("Café ☕ `@tool:transfer` ".encode()))

    def test_invalid_parts_produce_no_partial_output(self):
        self.assertNotEqual(render(["   "]).returncode, 0)
        self.assertNotEqual(render([{"kind":"participant","participant_ref":"p2","text":"@ Jane"}]).returncode, 0)
        for part in [{"kind": "tool", "text": "@tool:read_variables", "tool_ref": "read_variables",
                      "target": {"type": "call_variable", "tool": "update_variable"}},
                     {"kind": "tool", "text": "@tool:done", "tool_ref": "done",
                      "target": {"type": "platform", "tool": "hangup", "extra": True}},
                     {"kind": "variable", "text": "{{bad section.x}}", "section": "bad section", "field": "x"},
                     {"kind": "participant", "text": "@participant:a", "participant_ref": "b", "syntax": "qualified"},
                     {"kind": "tool", "text": "@tool:missing"}, {"kind": "other"}, 23]:
            result = render(["private-sentinel", part])
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stdout, "")
            self.assertNotIn("private-sentinel", result.stderr)


if __name__ == "__main__":
    unittest.main()
