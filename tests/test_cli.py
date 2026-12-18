import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from unveil import integration
from unveil.cli import inspect, script


class Workflow(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(self.tmp.name)
        env = patch.dict(
            os.environ, HOME=self.tmp.name, CLAUDE_CONFIG_DIR=str(self.home / ".claude")
        )
        env.start()
        self.addCleanup(env.stop)

    def test_setup_repeat_and_remove(self):
        integration.setup("both")
        integration.setup("both")
        folders = integration.destinations()
        for folder in folders.values():
            self.assertTrue((folder / "SKILL.md").exists())
        integration.setup("claude", remove=True)
        self.assertTrue((folders["codex"] / "SKILL.md").is_file())
        self.assertFalse(folders["claude"].exists())

    def test_user_files_are_preserved(self):
        integration.setup("codex")
        skill = integration.destinations()["codex"] / "SKILL.md"
        skill.write_text("custom")
        for remove in (False, True):
            with self.assertRaises(ValueError):
                integration.setup("codex", remove=remove)
        self.assertEqual(skill.read_text(), "custom")

    def test_local_offline(self):
        (self.home / "README.md").write_text("English")
        (self.home / "README.pt-BR.md").write_text("Português")
        with patch("unveil.cli.fetch", side_effect=AssertionError):
            info, text, _ = inspect(self.tmp.name)
        self.assertTrue(info["local"])
        self.assertEqual(text, "Português")

    def test_no_symlinked_readme(self):
        (self.home / "README.md").symlink_to(__file__)
        self.assertFalse(inspect(self.tmp.name)[1])

    def test_story_validation(self):
        def scene(kind):
            return {"kind": kind, "label": "Olá", "body": "teste", "speech": "Teste."}

        self.assertEqual(
            script([scene("hero"), scene("end")], "Example")[-1]["body"], "Example"
        )
        for bad in [
            [],
            [scene("hero"), scene("unknown")],
            [scene("hero"), dict(scene("end"), speech="")],
            [scene("hero"), dict(scene("code"), body="line\n" * 8), scene("end")],
        ]:
            with self.assertRaises(ValueError):
                script(bad, "Example")

    def test_refuse_unrelated_skill(self):
        folder = integration.destinations()["claude"]
        folder.mkdir(parents=True)
        with self.assertRaises(ValueError):
            integration.setup("both")
        self.assertFalse(integration.destinations()["codex"].exists())
