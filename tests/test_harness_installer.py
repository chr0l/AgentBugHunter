import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from cbh.harness.doctor import diagnose
from cbh.harness.installer import install, uninstall
from cbh.harness.models import InstallRequest, InstallScope
from cbh.harness.registry import harness_paths


REPO = Path(__file__).resolve().parents[1]


class HarnessInstallerTests(unittest.TestCase):
    def test_project_install_uses_shared_agent_catalog_and_native_adapters(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            project = root / "project"
            home = root / "home"
            project.mkdir()
            home.mkdir()
            with patch.dict(os.environ, {"CBH_HOME": str(root / "state")}):
                results = install(
                    InstallRequest(
                        source_root=REPO,
                        harnesses=("claude", "codex", "cursor", "devin"),
                        scope=InstallScope.PROJECT,
                        home=home,
                        project_root=project,
                    )
                )

            self.assertEqual(len(results), 4)
            self.assertTrue((project / ".agents/skills/hunt-idor/SKILL.md").is_file())
            self.assertTrue((project / ".agents/skills/cbh-scope/SKILL.md").is_file())
            self.assertTrue((project / ".claude/skills/hunt-idor/SKILL.md").is_file())
            self.assertTrue((project / ".claude/commands/scope.md").is_file())
            self.assertIn("cbh:managed:start", (project / "AGENTS.md").read_text())
            self.assertTrue(
                (project / ".cursor/rules/cbh.mdc").read_text().startswith("---\n")
            )
            self.assertTrue(
                (project / ".devin/rules/cbh.md").read_text().startswith("---\n")
            )

            scope_counts = {
                item.harness: item.skills
                for item in diagnose(
                    home=home,
                    project_root=project,
                    scope=InstallScope.PROJECT,
                    harnesses=("claude", "codex", "cursor", "devin"),
                )
            }
            self.assertEqual(scope_counts["claude"], 85)
            self.assertEqual(scope_counts["codex"], 101)
            self.assertEqual(scope_counts["cursor"], 101)
            self.assertEqual(scope_counts["devin"], 101)

    def test_install_is_idempotent(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            project = root / "project"
            home = root / "home"
            project.mkdir()
            home.mkdir()
            request = InstallRequest(
                source_root=REPO,
                harnesses=("codex",),
                scope=InstallScope.PROJECT,
                home=home,
                project_root=project,
            )
            with patch.dict(os.environ, {"CBH_HOME": str(root / "state")}):
                install(request)
                second = install(request)[0]
            self.assertFalse(second.changed)
            self.assertGreaterEqual(len(second.skipped), 85)

    def test_mcp_config_preserves_existing_servers(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            project = root / "project"
            home = root / "home"
            project.mkdir()
            home.mkdir()
            cursor_config = project / ".cursor/mcp.json"
            cursor_config.parent.mkdir(parents=True)
            cursor_config.write_text(
                json.dumps({"mcpServers": {"existing": {"command": "keep"}}}),
                encoding="utf-8",
            )
            from cbh.harness.models import McpServer

            with patch.dict(os.environ, {"CBH_HOME": str(root / "state")}):
                install(
                    InstallRequest(
                        source_root=REPO,
                        harnesses=("cursor",),
                        scope=InstallScope.PROJECT,
                        home=home,
                        project_root=project,
                        mcp_servers=(
                            McpServer(name="hackerone", command="python3", args=("server.py",)),
                        ),
                    )
                )
            servers = json.loads(cursor_config.read_text())["mcpServers"]
            self.assertIn("existing", servers)
            self.assertIn("hackerone", servers)

    def test_remote_burp_uses_claude_http_transport(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            project = root / "project"
            home = root / "home"
            project.mkdir()
            home.mkdir()
            from cbh.harness.models import McpServer

            with patch.dict(os.environ, {"CBH_HOME": str(root / "state")}):
                install(
                    InstallRequest(
                        source_root=REPO,
                        harnesses=("claude",),
                        scope=InstallScope.PROJECT,
                        home=home,
                        project_root=project,
                        mcp_servers=(
                            McpServer(name="burp", url="http://127.0.0.1:9876/mcp"),
                        ),
                    )
                )
            config = json.loads((project / ".mcp.json").read_text())
            self.assertEqual(
                config["mcpServers"]["burp"],
                {"type": "http", "url": "http://127.0.0.1:9876/mcp"},
            )

    def test_uninstall_keeps_shared_catalog_until_last_owner_is_removed(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            project = root / "project"
            home = root / "home"
            project.mkdir()
            home.mkdir()
            env = {"CBH_HOME": str(root / "state")}
            with patch.dict(os.environ, env):
                install(
                    InstallRequest(
                        source_root=REPO,
                        harnesses=("codex", "cursor"),
                        scope=InstallScope.PROJECT,
                        home=home,
                        project_root=project,
                    )
                )
                uninstall(
                    home=home,
                    project_root=project,
                    harnesses=("codex",),
                    scope=InstallScope.PROJECT,
                )
                self.assertTrue((project / ".agents/skills/hunt-idor/SKILL.md").is_file())
                uninstall(
                    home=home,
                    project_root=project,
                    harnesses=("cursor",),
                    scope=InstallScope.PROJECT,
                )
            self.assertFalse((project / ".agents/skills/hunt-idor").exists())

    def test_dry_run_does_not_create_project_files(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            project = root / "project"
            home = root / "home"
            project.mkdir()
            home.mkdir()
            with patch.dict(os.environ, {"CBH_HOME": str(root / "state")}):
                install(
                    InstallRequest(
                        source_root=REPO,
                        harnesses=("cursor",),
                        scope=InstallScope.PROJECT,
                        home=home,
                        project_root=project,
                        dry_run=True,
                    )
                )
            self.assertEqual(list(project.iterdir()), [])


class HarnessPathTests(unittest.TestCase):
    def test_project_shared_paths_are_explicit(self):
        home = Path("/tmp/home")
        project = Path("/tmp/project")
        expected = (project / ".agents/skills").resolve()
        for harness in ("codex", "cursor", "devin"):
            with self.subTest(harness=harness):
                paths = harness_paths(
                    harness,
                    InstallScope.PROJECT,
                    home=home,
                    project_root=project,
                )
                self.assertEqual(paths.skills, expected)


if __name__ == "__main__":
    unittest.main()
