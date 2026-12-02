"""Numerical regression checks for the notebook siphuncle builder."""

import json
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def load_builder():
    """Load notebook definitions without running notebook magics."""
    namespace = {}
    for name in ("maths", "siphuncle_builder"):
        notebook = json.loads((ROOT / "notebooks" / f"{name}.ipynb").read_text())
        for cell in notebook["cells"]:
            source = "".join(cell["source"])
            if cell["cell_type"] == "code" and not source.startswith("%"):
                exec(source, namespace)
    return namespace


class SiphuncleGeometryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.builder = load_builder()

    def test_frames_are_continuous_and_perpendicular(self):
        t = np.linspace(0, 6 * np.pi, 600)
        paths = [
            np.column_stack((t, t * 0, t * 0)),
            np.column_stack((np.cos(t), np.sin(t), t * 0)),
            np.column_stack((np.cos(t), np.sin(t), t / 2)),
            np.column_stack((t * 0, np.cos(t), np.sin(t))),
        ]
        for path in paths:
            w, h = self.builder["siphuncle_transport_frames"](path)
            steps = np.diff(path, axis=0)
            steps /= np.linalg.norm(steps, axis=1)[:, None]
            tangents = np.vstack((steps[0], steps[:-1] + steps[1:], steps[-1]))
            tangents /= np.linalg.norm(tangents, axis=1)[:, None]
            np.testing.assert_allclose(np.sum(w * tangents, axis=1), 0, atol=1e-12)
            np.testing.assert_allclose(np.sum(h * tangents, axis=1), 0, atol=1e-12)
            np.testing.assert_allclose(np.linalg.norm(w, axis=1), 1, atol=1e-12)
            self.assertTrue(np.all(np.sum(w[1:] * w[:-1], axis=1) > 0.99))

    def test_invalid_paths(self):
        for path in (
            [[0, 0, 0]],
            [[0, 0, 0], [0, 0, 0]],
            [[0, 0, 0], [1, 0, 0], [0, 0, 0]],
        ):
            with self.assertRaises(ValueError):
                self.builder["siphuncle_transport_frames"](path)

    def test_dense_mesh_preserves_endpoint_radius_and_growth(self):
        theta = np.linspace(0, 5, 101)
        phi = np.linspace(0, 2 * np.pi, 24, endpoint=False)
        vertices = np.array([[t, np.cos(p), np.sin(p)] for t in theta for p in phi])
        shell = (*vertices.T, [], [], [], [], [])
        for spacing in (None, 0.42):
            for terminal in (False, True):
                for taper in (False, True):
                    indices = self.builder["choose_siphuncle_indices"](
                        theta, spacing, 0.93, terminal
                    )
                    mesh = self.builder["build_siphuncle_mesh"](
                        theta,
                        shell,
                        aperture_points=24,
                        tube_points=18,
                        growth_mode="orthocone",
                        siphuncle_offset=0,
                        siphuncle_radius=0.2,
                        chamber_spacing=spacing,
                        siphuncle_end_fraction=0.93,
                        include_terminal_ring=terminal,
                        siphuncle_taper_enabled=taper,
                    )
                    vertices = np.array(mesh[:3]).T.reshape(-1, 18, 3)
                    self.assertEqual(len(vertices), indices[-1] + 1)
                    np.testing.assert_allclose(
                        vertices.mean(axis=1)[:, 0], theta[: len(vertices)]
                    )
                    np.testing.assert_allclose(
                        np.linalg.norm(
                            vertices - vertices.mean(axis=1)[:, None], axis=2
                        ),
                        0.2,
                    )
                    growth = mesh[-1]
                    self.assertEqual(max(growth), indices[-1])
                    self.assertTrue(np.all(np.diff(growth) >= 0))
                    faces = np.array(mesh[3:6]).T
                    self.assertLess(faces.max(), vertices.size // 3)
                    v = vertices.reshape(-1, 3)
                    areas = np.linalg.norm(
                        np.cross(
                            v[faces[:, 1]] - v[faces[:, 0]],
                            v[faces[:, 2]] - v[faces[:, 0]],
                        ),
                        axis=1,
                    )
                    self.assertTrue(np.all(areas > 0))

    def test_taper_limits(self):
        taper = self.builder["tapered_siphuncle_radius"]
        self.assertEqual(taper(0.2, 1, 2, False, min_radius=0, max_radius=0), 0.2)
        self.assertAlmostEqual(taper(0.2, 1, 2, True), 0.1)
        self.assertEqual(taper(0.2, 1, 2, True, min_radius=0.15), 0.15)
        self.assertEqual(taper(0.2, 4, 2, True, max_radius=0.3), 0.3)
