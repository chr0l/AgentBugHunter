import json
import re
import unittest
from pathlib import Path

import cbh


REPO = Path(__file__).resolve().parents[1]


class ReleaseMetadataTests(unittest.TestCase):
    def test_versions_are_consistent(self):
        pyproject = (REPO / "pyproject.toml").read_text(encoding="utf-8")
        project_version = re.search(r'^version = "([^"]+)"', pyproject, re.MULTILINE).group(1)
        portable = json.loads((REPO / "plugin.json").read_text(encoding="utf-8"))
        claude = json.loads((REPO / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
        cursor = json.loads((REPO / ".cursor-plugin/plugin.json").read_text(encoding="utf-8"))
        marketplace = json.loads(
            (REPO / ".claude-plugin/marketplace.json").read_text(encoding="utf-8")
        )
        self.assertEqual(cbh.__version__, project_version)
        self.assertEqual(portable["version"], project_version)
        self.assertEqual(claude["version"], project_version)
        self.assertEqual(cursor["version"], project_version)
        self.assertEqual(marketplace["plugins"][0]["version"], project_version)

    def test_portable_plugin_manifest_has_required_fields(self):
        manifest = json.loads((REPO / "plugin.json").read_text(encoding="utf-8"))
        for field in ("$schema", "name", "description", "version", "author"):
            self.assertIn(field, manifest)
        self.assertEqual(manifest["$schema"], "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json")
        self.assertTrue((REPO / "skills").is_dir())
        self.assertTrue((REPO / "mcp.json").is_file())
        self.assertTrue((REPO / ".cursor-plugin/plugin.json").is_file())


if __name__ == "__main__":
    unittest.main()
