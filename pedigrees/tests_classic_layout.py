"""Classic pedigree layout regression: PDF replaces CSV without changing ancestry."""
from pathlib import Path

from django.test import SimpleTestCase

ROOT = Path(__file__).resolve().parents[1]


class ClassicPedigreeLayoutContractTests(SimpleTestCase):
    def test_public_and_private_pedigree_restore_simple_columns_with_pdf(self):
        for relative, pdf_route in (
            ("pedigrees/templates/pedigrees/pedigree_detail.html", "pedigrees:export-pdf"),
            ("accounts/templates/accounts/member_pedigree_detail.html", "accounts:member-pedigree-export-pdf"),
        ):
            with self.subTest(relative=relative):
                template = (ROOT / relative).read_text(encoding="utf-8")
                self.assertIn('class="pedigree-board"', template)
                self.assertIn('class="pedigree-column"', template)
                self.assertIn("layer.display_nodes", template)
                self.assertIn(pdf_route, template)
                self.assertIn("Download pedigree (PDF)", template)
                self.assertNotIn("Download pedigree data (CSV)", template)
                self.assertNotIn("Export data (CSV)", template)
                self.assertNotIn("cca-tree-tools", template)
                self.assertNotIn("cca-tree-legend", template)
                self.assertNotIn("heritage-pedigree.js", template)
                self.assertIn('{% include "pedigrees/_analysis_report.html" %}', template)

    def test_mobile_classic_tree_keeps_horizontal_columns_and_deep_ancestry(self):
        css = (ROOT / "core/static/core/site.css").read_text(encoding="utf-8")
        # The abandoned single-generation navigator must not override the classic tree.
        self.assertNotIn(".pedigree-scroll#cca-pedigree-scroll { overflow-x: hidden", css)
        self.assertNotIn("#cca-pedigree-scroll .pedigree-board { display: block", css)
        self.assertNotIn("#cca-pedigree-scroll .pedigree-nodes { display: grid", css)
        start = css.index("/* Classic public and member pedigree:")
        end = css.index("@media print", start)
        mobile = css[start:end]
        self.assertIn("@media screen and (max-width: 760px)", mobile)
        self.assertIn("overflow-x: auto !important;", mobile)
        self.assertIn("width: max-content !important;", mobile)
        self.assertIn("height: auto !important;", mobile)
        self.assertIn(".pedigree-page .pedigree-column:nth-child(n + 6) {\n    display: flex !important;", mobile)
        self.assertIn("overflow: visible !important;", mobile)
        self.assertNotIn("display: none", mobile)
