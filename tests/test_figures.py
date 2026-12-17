"""Check the paper figure sources without rendering images or requiring CairoSVG."""

import unittest
from unittest.mock import patch

from scripts import build_icml_figures as figures


class TestFigureSources(unittest.TestCase):
    def test_builder_matches_published_svg_sources(self):
        with patch.object(figures, "save_svg_outputs") as save:
            figures.main()
        expected = {p.stem for p in figures.PAPER_DIR.glob("*.svg")}
        self.assertCountEqual((call.args[1] for call in save.call_args_list), expected)
        for call in save.call_args_list:
            svg, stem = call.args
            with self.subTest(figure=stem):
                stored = (figures.PAPER_DIR / f"{stem}.svg").read_text(encoding="utf-8")
                self.assertEqual(svg, stored)
