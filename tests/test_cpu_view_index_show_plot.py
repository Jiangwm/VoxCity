"""V41 (ADR 0040): CPU get_view_index honours show_plot like the GPU version."""
import warnings

import matplotlib
import numpy as np
import pytest

from tests.conftest import make_city
import voxcity.simulator.visibility.view as view

matplotlib.use("Agg")


@pytest.fixture
def city():
    c = make_city(shape=(6, 6, 6), meshsize=2.0)
    c.voxels.classes[:, :, 0] = 1
    c.voxels.classes[2:4, 2:4, 1:3] = -2
    return c


def _count_figures(monkeypatch):
    calls = []
    real = view.plt.figure

    def fake_figure(*a, **k):
        calls.append(1)
        return real(*a, **k)

    monkeypatch.setattr(view.plt, "figure", fake_figure)
    monkeypatch.setattr(view.plt, "show", lambda *a, **k: None)
    return calls


def test_default_still_plots(city, monkeypatch):
    calls = _count_figures(monkeypatch)
    view.get_view_index(city, mode="green", N_azimuth=4, N_elevation=2)
    assert len(calls) == 1


def test_show_plot_false_skips_plot_without_warning(city, monkeypatch):
    calls = _count_figures(monkeypatch)
    with warnings.catch_warnings(record=True) as rec:
        warnings.simplefilter("always")
        out = view.get_view_index(city, mode="green", N_azimuth=4, N_elevation=2, show_plot=False)
    assert calls == []
    assert not [w for w in rec if "unknown keyword" in str(w.message)]
    ref = view.get_view_index(city, mode="green", N_azimuth=4, N_elevation=2)
    np.testing.assert_array_equal(out, ref)
