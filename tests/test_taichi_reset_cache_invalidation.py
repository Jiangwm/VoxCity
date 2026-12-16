"""Regression: a ti.reset() issued by one GPU module must invalidate the
Taichi-field caches of the others (V42b).

Before the fix, the visibility module reset the Taichi runtime when the domain
shape changed (e.g. inside the diffuse/SVF path) while the solar module kept
its cached GPU ray tracer, whose fields then belonged to a destroyed runtime.
The next direct-solar kernel launch segfaulted the interpreter.
"""
import importlib
import os
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def test_reset_runs_registered_callbacks_once_each():
    it = importlib.import_module("voxcity.simulator_gpu.init_taichi")

    calls = []

    def cb():
        calls.append(1)

    before = list(it._RESET_CALLBACKS)
    try:
        assert it.register_reset_callback(cb) is cb
        it.register_reset_callback(cb)  # duplicate registration is a no-op
        was_init = it._TAICHI_INITIALIZED
        it.reset()
        assert calls == [1]
        assert it.is_initialized() is False
        it._TAICHI_INITIALIZED = was_init
    finally:
        it._RESET_CALLBACKS[:] = before


def test_solar_and_visibility_caches_registered():
    it = importlib.import_module("voxcity.simulator_gpu.init_taichi")
    from voxcity.simulator_gpu.solar.integration import caching
    import voxcity.simulator_gpu.visibility.integration as vis

    assert caching._drop_solar_field_caches in it._RESET_CALLBACKS
    assert vis._drop_visibility_field_caches in it._RESET_CALLBACKS

    sentinel = object()
    old = (caching._gpu_ray_tracer_cache, caching._radiation_model_cache,
           caching._building_radiation_model_cache, caching._volumetric_flux_cache)
    try:
        caching._gpu_ray_tracer_cache = sentinel
        caching._radiation_model_cache = sentinel
        caching._building_radiation_model_cache = sentinel
        caching._volumetric_flux_cache = sentinel
        caching._drop_solar_field_caches()
        assert caching._gpu_ray_tracer_cache is None
        assert caching._radiation_model_cache is None
        assert caching._building_radiation_model_cache is None
        assert caching._volumetric_flux_cache is None
    finally:
        (caching._gpu_ray_tracer_cache, caching._radiation_model_cache,
         caching._building_radiation_model_cache, caching._volumetric_flux_cache) = old


_SCRIPT = textwrap.dedent('''
    import sys
    sys.path.insert(0, {root!r})
    import numpy as np
    from tests.conftest import make_city
    from tests.test_sun_below_horizon import _city
    import voxcity.simulator_gpu.visibility.integration as gpu
    from voxcity.simulator_gpu.solar.integration import ground

    a = make_city(shape=(8, 8, 8), meshsize=2.0)
    a.voxels.classes[:, :, 0] = 1
    gpu.get_sky_view_factor_map(a, N_azimuth=8, N_elevation=4)  # caches an 8x8x8 domain
    b = _city()
    d = ground.get_direct_solar_irradiance_map(b, 180, 30.0, 800.0)   # caches solar ray tracer
    f = ground.get_diffuse_solar_irradiance_map(b, 50.0)              # visibility resets runtime
    g = ground.get_global_solar_irradiance_map(b, 180, 30.0, 800.0, 50.0)  # used to segfault
    d, f, g = (np.asarray(x, dtype=float) for x in (d, f, g))
    m = ~np.isnan(g)
    assert np.allclose(g[m], d[m] + f[m], atol=1e-3), "global != direct + diffuse"
    print("OK", float(np.nanmax(g)))
''')


@pytest.mark.gpu
def test_visibility_reset_does_not_leave_stale_solar_fields():
    env = dict(os.environ, TAICHI_ARCH="cpu")
    env.pop("NUMBA_DISABLE_JIT", None)
    env["NUMBA_DISABLE_JIT"] = "1"
    proc = subprocess.run(
        [sys.executable, "-c", _SCRIPT.format(root=str(ROOT))],
        cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=600,
    )
    assert proc.returncode == 0, (proc.returncode, proc.stderr[-2000:])
    assert "OK" in proc.stdout
