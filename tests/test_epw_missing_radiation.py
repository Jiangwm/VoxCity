"""EPW missing-value sentinels (9999) and negatives never reach the solar simulators (ADR 0031)."""
import logging

import numpy as np
import pytest

HEADER = [
    "LOCATION,TestCity,TX,USA,TMY3,722590,32.89,-97.02,-6.0,180.0\n",
    "DESIGN CONDITIONS,0\n",
    "TYPICAL/EXTREME PERIODS,0\n",
    "GROUND TEMPERATURES,0\n",
    "HOLIDAYS/DAYLIGHT SAVINGS,No,0,0,0\n",
    "COMMENTS 1,x\n",
    "COMMENTS 2,\n",
    "DATA PERIODS,1,1,Data,Sunday, 1/ 1,12/31\n",
]


def _row(hour, ghi, dni, dhi):
    head = f"2021,6,1,{hour},0,?0?0?0?0?0?0?0?0?0?0?0?0?0?0?0?0?0?0*0A0A0A0A0A0A0E0E0,25.0,15.0,60,101300,0,0,300"
    tail = "0,0,0,0,180,3.0,0,0,10000,77777,0,0,0,0,0,0,0.5,0.1,0.2"
    return f"{head},{ghi},{dni},{dhi},{tail}\n"


@pytest.fixture
def epw(tmp_path):
    rows = [_row(10, 500, 700, 100), _row(11, 9999, 9999, 120), _row(12, 400, 650, -5), _row(13, 300, 600, 9999)]
    p = tmp_path / "w.epw"
    p.write_text("".join(HEADER + rows))
    return p


class _Cap(logging.Handler):
    def __init__(self):
        super().__init__(logging.WARNING)
        self.msgs = []

    def emit(self, record):
        self.msgs.append(record.getMessage())


@pytest.fixture
def warnings_seen():
    h = _Cap()
    lg = logging.getLogger("voxcity")
    lg.addHandler(h)
    try:
        yield h.msgs
    finally:
        lg.removeHandler(h)


def test_cpu_reader_replaces_sentinels_and_negatives(epw, warnings_seen):
    from voxcity.utils.weather import read_epw_for_solar_simulation

    df, lon, lat, tz, elev = read_epw_for_solar_simulation(str(epw))
    assert df["DNI"].tolist() == [700.0, 0.0, 650.0, 600.0]
    assert df["DHI"].tolist() == [100.0, 120.0, 0.0, 0.0]
    assert (lon, lat, tz) == (-97.02, 32.89, -6.0)
    assert any("DNI" in m and "1 missing" in m for m in warnings_seen)
    assert any("DHI" in m and "1 missing" in m and "1 negative" in m for m in warnings_seen)


def test_gpu_reader_replaces_sentinels_and_negatives(epw):
    from voxcity.simulator_gpu.solar.epw import read_epw_solar_data

    d = read_epw_solar_data(str(epw))
    np.testing.assert_array_equal(d.dni, [700.0, 0.0, 650.0, 600.0])
    np.testing.assert_array_equal(d.dhi, [100.0, 120.0, 0.0, 0.0])
    np.testing.assert_array_equal(d.ghi, [500.0, 0.0, 400.0, 300.0])


def test_clean_values_untouched_and_no_warning(warnings_seen):
    from voxcity.utils.weather.epw import clean_epw_radiation

    vals = np.array([0.0, 120.5, 1000.0, 9998.0])
    out = clean_epw_radiation(vals, "DNI")
    np.testing.assert_array_equal(out, vals)
    assert out is not vals
    assert not warnings_seen
