import unittest

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np

from mathplotlib_B_API import display


class TestArraySampleRange(unittest.TestCase):

    def test_slider_updates_array_and_linked_plot(self):
        d = display(span=2, step=0.05, neg=True)

        ax_graph = d.ax(0, 0)
        ax_limit = d.ax(1, 0)
        ax_delta = d.ax(2, 0)
        ax_scale = d.ax(3, 0)

        limit = ax_limit.slider(
            name="Sampling limit",
            start=-d.span,
            stop=d.span,
            init=1,
        )

        delta = ax_delta.slider(
            name="Sample spacing",
            start=abs(d.step),
            stop=0.5,
            init=0.1,
            step_res=1,
        )

        scale = ax_scale.slider(
            name="Scale",
            start=0,
            stop=3,
            init=1,
        )

        samples = d.array().sample_range(
            value=limit,
            delta=delta,
        )

        curve = ax_graph.plot(
            func=lambda x, scale: scale * np.cos(x),
            points=samples,
        )
        curve.update("scale", scale)

        fig = d.build()

        try:
            # Initial output is calculated from Slider initial values.
            self.assertIsInstance(samples.points, np.ndarray)
            self.assertTrue(np.isclose(samples.points[0], -d.span))
            self.assertTrue(np.allclose(np.diff(samples.points), 0.1))

            initial_count = len(samples.points)

            # Changing the upper bound recalculates the Array.
            limit.build.set_val(1.5)
            self.assertGreater(len(samples.points), initial_count)

            # Changing delta changes the Array's sampling stride.
            delta.build.set_val(0.2)
            self.assertTrue(np.allclose(np.diff(samples.points), 0.2))

            # The dependent Plot receives the new X samples and recalculates Y.
            segment = curve.build.get_segments()[0]
            np.testing.assert_allclose(segment[:, 0], samples.points)
            self.assertEqual(len(segment), len(samples.points))

            initial_y = segment[:, 1].copy()
            scale.build.set_val(2)
            updated_y = curve.build.get_segments()[0][:, 1]
            self.assertFalse(np.allclose(initial_y, updated_y))

        finally:
            plt.close(fig)

    def test_non_positive_delta_is_rejected(self):
        d = display(span=1, step=0.05, neg=True)
        samples = d.array().sample_range(value=0.5, delta=0.1)

        with self.assertRaises(ValueError):
            samples._sample_range(value=0.5, delta=0)


if __name__ == "__main__":
    unittest.main()
