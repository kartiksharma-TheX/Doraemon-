#!/usr/bin/env python3
"""Offline guards for the PC launcher contract. Real playback proof stays in Actions."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
LAUNCH = (ROOT / "Tools" / "launch-check.ps1").read_text(encoding="utf-8")
HELPER_PATH = ROOT / "Tools" / "invoke-pc-button.ps1"
UI = (ROOT / "Assets" / "_Project" / "Scripts" / "Game" / "GameUi.cs").read_text(encoding="utf-8")
GAME = (ROOT / "Assets" / "_Project" / "Scripts" / "Game" / "GameRoot.cs").read_text(encoding="utf-8")
MANIFEST = (ROOT / "Packages" / "manifest.json").read_text(encoding="utf-8")
NAMES = (ROOT / "Assets" / "_Project" / "Resources" / "Data" / "Names.asset").read_text(encoding="utf-8")


class PcLauncherRegressionTests(unittest.TestCase):
    def test_new_game_is_not_a_fixed_coordinate_or_named_helper_click(self):
        self.assertNotRegex(LAUNCH, r"(?m)^\s*Click\s+100\s+268\s*$")
        self.assertNotIn("invoke-pc-button.ps1", LAUNCH)

    def test_launch_check_starts_new_game_in_game_code(self):
        self.assertIn("'-launch-check'", LAUNCH)
        self.assertIn('"-launch-check"', GAME)
        self.assertIn("LaunchCheckWanted", GAME)
        self.assertRegex(GAME, r"else if \(LaunchCheckWanted\)\s*\{[^}]*NewGame\(\)")

    def test_named_ui_automation_and_its_package_are_removed(self):
        self.assertFalse(HELPER_PATH.exists())
        self.assertNotIn("UIAutomationClient", LAUNCH)
        self.assertNotIn("AccessibilityHierarchy", UI)
        self.assertNotIn("UnityEngine.Accessibility", UI)
        self.assertNotIn("com.unity.modules.accessibility", MANIFEST)

    def test_normal_title_button_and_tour_precedence_remain(self):
        self.assertIn('Button(c, "New game", game.AskForNewGame)', UI)
        self.assertIn("if (Tour.Wanted)", GAME)
        self.assertIn("else if (LaunchCheckWanted)", GAME)

    def test_title_remains_canonical(self):
        self.assertIn('text: "NOWHERE — The Wish Door"', NAMES)


if __name__ == "__main__":
    unittest.main()
