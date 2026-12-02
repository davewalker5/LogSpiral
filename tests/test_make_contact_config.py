import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from make_contact_config import get_file_annotations


class ContactConfigTests(unittest.TestCase):
    def test_render_filename_annotations(self):
        cases = {
            "necklace-opaque-back-inverted.png": (
                "necklace",
                "Necklace",
                "Opaque",
                "Back Inverted",
            ),
            "necklace-opaque-spire-oblique.png": (
                "necklace",
                "Necklace",
                "Opaque",
                "Spire Oblique",
            ),
            "nautilus-opaque-iso.png": ("nautilus", "Nautilus", "Opaque", "Isometric"),
            "smooth-nautilus-transparent-spire-oblique.png": (
                "smooth-nautilus",
                "Smooth Nautilus",
                "Transparent",
                "Spire Oblique",
            ),
        }
        for filename, expected in cases.items():
            with self.subTest(filename=filename):
                self.assertEqual(get_file_annotations(Path(filename)), expected)

    def test_invalid_filename_has_clear_error(self):
        with self.assertRaisesRegex(ValueError, "Invalid render filename"):
            get_file_annotations(Path("unrecognised.png"))
