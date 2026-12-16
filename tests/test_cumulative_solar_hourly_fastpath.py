"""Differential tests for the hourly cumulative-solar loop (ADR 0014).

The legacy loop (iterrows + solar_positions.loc + one direct-map call per hour)
and the legacy per-cell .at solar-position builder are copied here verbatim
and must give bit-identical results to the positional / zero-DNI fast path.
"""
import numpy as np
import pandas as pd
import pytest
import pytz
from astral import Observer
from astral.sun import azimuth, elevation

from tests.conftest import make_city
from voxcity.simulator.solar import temporal
from voxcity.simulator.solar.radiation import (
    get_diffuse_solar_irradiance_map,
    get_direct_solar_irradiance_map,
)


def _legacy_positions(times, lon, lat):
    observer = Observer(latitude=lat, longitude=lon)
    df_pos = pd.DataFrame(index=times, columns=['azimuth', 'elevation'], dtype=float)
    for t in times:
        el = elevation(observer=observer, dateandtime=t)
        az = azimuth(observer=observer, dateandtime=t)
        df_pos.at[t, 'elevation'] = el
        df_pos.at[t, 'azimuth'] = az
    return df_pos


def _city():
    city = make_city(shape=(14, 12, 10), meshsize=2.0)
    v = np.zeros((14, 12, 10), dtype=np.int8)
    v[:, :, 0] = 1
    v[3:6, 4:8, 0:6] = -3
    v[9, 2:5, 1:4] = -2
    v[11:13, 9:11, 0] = 9      # water -> NaN observers
    city.voxels.classes = v
    return city


def _df(dtype=float, nan_hour=False):
    idx = pd.date_range("2019-06-01 00:00", periods=48, freq="h")
    rng = np.random.default_rng(1)
    day = (idx.hour.values > 5) & (idx.hour.values < 19)
    dni = np.where(day, rng.integers(0, 800, 48), 0).astype(dtype)
    dni[14] = 0                # an overcast daytime hour
    dhi = np.where(day, rng.integers(0, 200, 48), 0).astype(dtype)
    df = pd.DataFrame({"DNI": dni, "DHI": dhi}, index=idx)
    if nan_hour:
        df.loc[idx[12], "DNI"] = np.nan
    return df


def _legacy_cumulative(city, df, lon, lat, tz, sdni, sdhi, **kwargs):
    local = df.copy()
    local.index = local.index.tz_localize(pytz.FixedOffset(int(tz * 60)))
    utc = local.tz_convert(pytz.UTC)
    solar_positions = _legacy_positions(utc.index, lon, lat)
    dk = dict(kwargs, show_plot=False, obj_export=False)
    base = get_diffuse_solar_irradiance_map(city, diffuse_irradiance=1.0, **dk)
    nx, ny, _ = city.voxels.classes.shape
    cum = np.zeros((nx, ny))
    mask = np.ones((nx, ny), dtype=bool)
    rk = dict(kwargs, show_plot=False, view_point_height=kwargs.get("view_point_height", 1.5),
              obj_export=False)
    for idx, (time_utc, row) in enumerate(utc.iterrows()):
        DNI = float(row['DNI']) * sdni
        DHI = float(row['DHI']) * sdhi
        solpos = solar_positions.loc[time_utc]
        direct = get_direct_solar_irradiance_map(
            city, float(solpos['azimuth']), float(solpos['elevation']),
            direct_normal_irradiance=DNI, **rk)
        g = direct + base * DHI
        mask &= ~np.isnan(g)
        cum += np.nan_to_num(g, nan=0.0)
    cum[~mask] = np.nan
    return cum


_KW = dict(N_azimuth=8, N_elevation=3)


@pytest.mark.parametrize("dtype,nan_hour,roofs,scale", [
    (float, False, False, (1.0, 1.0)),
    (np.int64, False, False, (0.7, 1.3)),
    (float, True, False, (1.0, 1.0)),
    (float, False, True, (1.0, 0.5)),
])
def test_hourly_path_bit_identical(dtype, nan_hour, roofs, scale):
    city = _city()
    df = _df(dtype, nan_hour)
    kw = dict(_KW, include_building_roofs=roofs)
    new = temporal.get_cumulative_global_solar_irradiance(
        city, df, 139.7, 35.68, 9, scale[0], scale[1],
        start_time="06-01 00:00:00", end_time="06-02 23:00:00", show_plot=False, **kw)
    old = _legacy_cumulative(city, df, 139.7, 35.68, 9, scale[0], scale[1], **kw)
    np.testing.assert_array_equal(new, old)
    if nan_hour:
        assert np.isnan(old).all()  # a NaN DNI hour masks every cell in both paths
    else:
        assert np.isnan(old).any() and np.nanmax(old) > 0


def test_zero_dni_hours_skip_ray_tracing(monkeypatch):
    calls = []
    real = temporal.get_direct_solar_irradiance_map

    def spy(*a, **k):
        calls.append(k["direct_normal_irradiance"])
        return real(*a, **k)

    monkeypatch.setattr(temporal, "get_direct_solar_irradiance_map", spy)
    df = _df()
    temporal.get_cumulative_global_solar_irradiance(
        _city(), df, 139.7, 35.68, 9, start_time="06-01 00:00:00",
        end_time="06-02 23:00:00", show_plot=False, **_KW)
    n_nonzero = int((df["DNI"] != 0).sum())
    # One call fixes the NaN mask (the first hour, DNI 0), then only non-zero hours trace.
    assert len(calls) == n_nonzero + 1
    assert calls[0] == 0.0


def test_solar_positions_match_legacy_builder():
    times = pd.date_range("2019-03-20 00:00", periods=30, freq="37min", tz="UTC")
    new = temporal.get_solar_positions_astral(times, 139.7, 35.68)
    old = _legacy_positions(times, 139.7, 35.68)
    pd.testing.assert_frame_equal(new, old, check_exact=True)
    empty = times[:0]
    pd.testing.assert_frame_equal(temporal.get_solar_positions_astral(empty, 0, 0),
                                  _legacy_positions(empty, 0, 0), check_exact=True)
