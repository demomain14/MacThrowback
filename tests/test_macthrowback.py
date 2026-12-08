import unittest
from unittest.mock import patch

import macthrowback


class InstallerParsingTests(unittest.TestCase):
    def test_extracts_and_sorts_versions_newest_first(self):
        output = """\
* Title: macOS Sonoma, Version: 14.7.2, Size: 14000KiB
* Title: macOS Ventura, Version: 13.7.6, Size: 13000KiB
* Title: macOS Sonoma, Version: 14.7.2, Size: 14000KiB
"""
        with patch.object(macthrowback, "require_macos"):
            with patch.object(macthrowback, "run_capture", return_value=output):
                self.assertEqual(
                    macthrowback.get_available_installer_versions(),
                    ["14.7.2", "13.7.6"],
                )

    def test_download_rejects_version_not_offered_by_apple(self):
        with patch.object(
            macthrowback, "get_available_installer_versions", return_value=["14.7.2"]
        ):
            with self.assertRaisesRegex(RuntimeError, "does not currently list"):
                macthrowback.command_download(type("Args", (), {"version": "10.13.6"})())

    def test_download_rejects_malformed_version(self):
        with self.assertRaisesRegex(RuntimeError, "Version must look like"):
            macthrowback.command_download(type("Args", (), {"version": "latest"})())

    def test_running_without_command_opens_terminal_menu(self):
        with patch.object(macthrowback, "command_gui") as gui:
            self.assertEqual(macthrowback.main([]), 0)
            gui.assert_called_once()


if __name__ == "__main__":
    unittest.main()
