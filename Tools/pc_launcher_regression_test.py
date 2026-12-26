#!/usr/bin/env python3
"""Offline guards for the PC launcher contract. Real playback proof stays in Actions."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
LAUNCH = (ROOT / "Tools" / "launch-check.ps1").read_text(encoding="utf-8")
HELPER = (ROOT / "Tools" / "invoke-pc-button.ps1").read_text(encoding="utf-8") if (ROOT / "Tools" / "invoke-pc-button.ps1").exists() else ""
UI = (ROOT / "Assets" / "_Project" / "Scripts" / "Game" / "GameUi.cs").read_text(encoding="utf-8")
NAMES = (ROOT / "Assets" / "_Project" / "Resources" / "Data" / "Names.asset").read_text(encoding="utf-8")


class PcLauncherRegressionTests(unittest.TestCase):
    def test_new_game_is_not_a_fixed_coordinate_click(self):
        self.assertNotRegex(LAUNCH, r"(?m)^\s*Click\s+100\s+268\s*$")

    def test_new_game_is_activated_through_named_ui_automation(self):
        self.assertIn("invoke-pc-button.ps1", LAUNCH)
        self.assertIn("UIAutomationClient", HELPER)
        self.assertIn("NameProperty", HELPER)
        self.assertIn("InvokePattern", HELPER)
        self.assertRegex(HELPER, r"(['\"])New game\1")

    def test_window_handle_crosses_powershell_as_decimal_text(self):
        self.assertIn("param([string]$WindowHandle", HELPER)
        self.assertIn("[IntPtr]::new([long]$WindowHandle)", HELPER)
        self.assertIn("FromHandle($windowHandle)", HELPER)

    def test_launch_check_mode_exposes_the_button_to_ui_automation(self):
        self.assertIn("'-launch-check'", LAUNCH)
        self.assertIn('"-launch-check"', UI)
        self.assertIn("AccessibilityHierarchy", UI)
        self.assertIn("NavigationSubmitEvent", UI)

    def test_title_remains_canonical(self):
        self.assertIn('text: "NOWHERE — The Wish Door"', NAMES)


if __name__ == "__main__":
    unittest.main()
