import json
import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch

from cbh.agents import available_backends, get_runner
from cbh.agents.base import CodexRunner, CursorRunner, DevinRunner


class AgentAdapterCommandTests(unittest.TestCase):
    def test_codex_uses_noninteractive_json_mode(self):
        runner = CodexRunner()
        command, _ = runner.command(
            "investigate",
            model=None,
            max_turns=4,
            skills_on=False,
            cwd=Path("/tmp/project"),
        )
        self.assertEqual(command[:3], ["codex", "exec", "--json"])
        self.assertIn("--output-last-message", command)

    def test_cursor_uses_print_and_json_output(self):
        runner = CursorRunner()
        with patch.object(runner, "available", return_value="cursor-agent"):
            command, _ = runner.command(
                "investigate",
                model=None,
                max_turns=4,
                skills_on=False,
                cwd=Path("/tmp/project"),
            )
        self.assertEqual(command[:3], ["cursor-agent", "-p", "--output-format"])
        self.assertEqual(command[command.index("--output-format") + 1], "json")

    def test_devin_uses_documented_print_separator(self):
        runner = DevinRunner()
        command, _ = runner.command(
            "investigate",
            model=None,
            max_turns=4,
            skills_on=False,
            cwd=Path("/tmp/project"),
        )
        self.assertEqual(command[:3], ["devin", "-p", "--"])


class AgentAdapterParsingTests(unittest.TestCase):
    def test_codex_extracts_last_agent_message_from_jsonl(self):
        runner = CodexRunner()
        stdout = "\n".join(
            [
                json.dumps({"type": "thread.started"}),
                json.dumps(
                    {
                        "type": "item.completed",
                        "item": {"type": "agent_message", "text": '{"vulnerable": false}'},
                    }
                ),
            ]
        )
        result = runner.parse(stdout, "", 0, 0.1, {})
        self.assertEqual(result["result"], '{"vulnerable": false}')
        self.assertIsNone(result["error"])

    def test_cursor_maps_structured_error(self):
        runner = CursorRunner()
        result = runner.parse(
            json.dumps({"is_error": True, "result": "permission denied"}),
            "",
            0,
            0.1,
            {},
        )
        self.assertEqual(result["error"], "agent-error")

    def test_registry_rejects_unknown_backend(self):
        with self.assertRaises(ValueError):
            get_runner("unknown")


class AgentAdapterProcessTests(unittest.TestCase):
    def test_codex_jsonl_run_returns_agent_message(self):
        completed = subprocess.CompletedProcess(
            ["codex"],
            returncode=0,
            stdout=json.dumps(
                {
                    "type": "item.completed",
                    "item": {"type": "agent_message", "text": "codex result"},
                }
            ),
            stderr="",
        )
        with patch("cbh.agents.base.subprocess.run", return_value=completed):
            result = get_runner("codex").run("task")
        self.assertEqual(result["result"], "codex result")
        self.assertIsNone(result["error"])

    def test_devin_plain_stdout_becomes_agent_result(self):
        completed = subprocess.CompletedProcess(
            ["devin"], returncode=0, stdout="analysis complete", stderr=""
        )
        with patch("cbh.agents.base.subprocess.run", return_value=completed):
            result = get_runner("devin").run("task")
        self.assertEqual(result["result"], "analysis complete")
        self.assertIsNone(result["error"])


if __name__ == "__main__":
    unittest.main()
