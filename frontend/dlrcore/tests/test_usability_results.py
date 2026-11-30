"""Tests for the criterion 3 gate: bars, sheet, scoring, review, findings, date order (UI-03, UI-17, UI-19)."""

import shutil
from io import StringIO

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase

from . import usability_results as ur


class BarsTests(SimpleTestCase):
    def test_the_bars_parse_with_the_d_08_values(self):
        bars = ur.parse_bars(ur.RESULTS_PATH.read_text(encoding="utf-8"))
        self.assertEqual(bars["BAR-UI03-MIN-CORRECT"][0], "4")
        self.assertEqual(bars["BAR-RT-MEDIAN-S"][0], "10")
        self.assertEqual(bars["BAR-SAT-MEAN"][0], "4.0")
        self.assertEqual(bars["BAR-TASK-CAP-S"][0], "60")
        self.assertIn("BAR-LAG-S", bars)
        self.assertEqual(bars["BAR-LAG-S"][0], "120")
        self.assertIn("300", bars["BAR-LAG-S"][1])

    def test_all_eleven_bar_lines_are_present(self):
        bars = ur.parse_bars(ur.RESULTS_PATH.read_text(encoding="utf-8"))
        self.assertEqual(len(bars), 11)
        self.assertTrue({"BAR-STATUS", "BAR-RULE-UI03", "BAR-RULE-TASKS", "BAR-RULE-TIMING"} <= set(bars))
        self.assertTrue({"BAR-RULE-REPEAT", "BAR-RULE-FIXTURES"} <= set(bars))

    def test_bar_lines_appear_only_in_the_bars_section(self):
        text = ur.RESULTS_PATH.read_text(encoding="utf-8")
        inside, outside = ur._bars_section(text)
        self.assertEqual([line for line in outside if ur.BAR_PREFIX in line], [])
        for line in inside:
            if ur.BAR_PREFIX in line:
                self.assertTrue(line.startswith("- BAR-"), line)

    def test_a_bar_prefix_outside_the_section_is_refused(self):
        text = "## Pre-registered bars\n- BAR-STATUS: proposed | x\n\n## Other\nsee BAR-STATUS here\n"
        with self.assertRaises(ValueError):
            ur.parse_bars(text)

    def test_a_document_without_the_section_is_refused(self):
        with self.assertRaises(ValueError):
            ur.parse_bars("# Title\n\nno bars\n")

    def test_no_em_or_en_dash_in_the_results_document(self):
        text = ur.RESULTS_PATH.read_text(encoding="utf-8")
        self.assertNotIn("—", text)
        self.assertNotIn("–", text)

    def test_the_bars_have_a_commit_time(self):
        if shutil.which("git") is None:
            self.skipTest("git is not available on this machine")
        stamp = ur.bars_commit_time(ur.RESULTS_PATH)
        self.assertIsNotNone(stamp)
        self.assertIsNotNone(stamp.tzinfo)


class ResultsGateTests(SimpleTestCase):
    def test_check_results_is_open_while_the_bars_are_proposed(self):
        out = StringIO()
        with self.assertRaises(CommandError) as caught:
            call_command("check_results", stdout=out)
        self.assertEqual(caught.exception.returncode, 1)
        self.assertIn("bars not confirmed", out.getvalue())
