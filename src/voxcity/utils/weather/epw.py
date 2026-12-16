from pathlib import Path
from typing import Tuple, Union
import numpy as np
import pandas as pd

from ..logging import get_logger

_logger = get_logger(__name__)

# EPW "missing" sentinel for the radiation fields (EnergyPlus Auxiliary
# Programs, EPW data dictionary): 9999 for direct/diffuse/global radiation.
EPW_RADIATION_MISSING = 9999.0


def clean_epw_radiation(values, name: str = "radiation") -> np.ndarray:
    """Replace EPW missing-value sentinels (>= 9999) and negatives with 0 W/m².

    Feeding 9999 W/m² hours into the solar simulators produced irradiance
    totals many times the solar constant; a negative value is impossible.
    Missing hours count as no radiation, and a warning reports how many
    were replaced (ADR 0031).
    """
    arr = np.asarray(values, dtype=np.float64).copy()
    missing = arr >= EPW_RADIATION_MISSING
    negative = arr < 0
    n_missing, n_negative = int(missing.sum()), int(negative.sum())
    if n_missing or n_negative:
        _logger.warning(
            "EPW %s: replaced %d missing (>= 9999) and %d negative values with 0",
            name, n_missing, n_negative,
        )
        arr[missing | negative] = 0.0
    return arr



def clamp_negative_irradiance(value, name: str):
    """Clamp a negative DNI/DHI passed straight to a solar API to 0 W/m².

    Same policy as clean_epw_radiation for EPW files: negative irradiance is
    impossible, so it counts as no radiation and a warning is logged
    (ADR 0041). Non-negative input (and None/NaN) is returned unchanged,
    as the same object.
    """
    if value is None:
        return value
    arr = np.asarray(value, dtype=np.float64)
    negative = arr < 0
    if not negative.any():
        return value
    _logger.warning("%s=%s is negative; using 0 W/m² instead", name,
                    value if arr.ndim == 0 else f"<{int(negative.sum())} negative values>")
    if arr.ndim == 0:
        return 0.0
    out = arr.copy()
    out[negative] = 0.0
    return out

def process_epw(epw_path: Union[str, Path]) -> Tuple[pd.DataFrame, dict]:
    """
    Process an EPW file into a pandas DataFrame and header metadata.
    """
    columns = [
        'Year', 'Month', 'Day', 'Hour', 'Minute',
        'Data Source and Uncertainty Flags',
        'Dry Bulb Temperature', 'Dew Point Temperature',
        'Relative Humidity', 'Atmospheric Station Pressure',
        'Extraterrestrial Horizontal Radiation',
        'Extraterrestrial Direct Normal Radiation',
        'Horizontal Infrared Radiation Intensity',
        'Global Horizontal Radiation',
        'Direct Normal Radiation', 'Diffuse Horizontal Radiation',
        'Global Horizontal Illuminance',
        'Direct Normal Illuminance', 'Diffuse Horizontal Illuminance',
        'Zenith Luminance', 'Wind Direction', 'Wind Speed',
        'Total Sky Cover', 'Opaque Sky Cover', 'Visibility',
        'Ceiling Height', 'Present Weather Observation',
        'Present Weather Codes', 'Precipitable Water',
        'Aerosol Optical Depth', 'Snow Depth',
        'Days Since Last Snowfall', 'Albedo',
        'Liquid Precipitation Depth', 'Liquid Precipitation Quantity'
    ]

    with open(epw_path, 'r') as f:
        lines = f.readlines()

    headers = {
        'LOCATION': lines[0].strip(),
        'DESIGN_CONDITIONS': lines[1].strip(),
        'TYPICAL_EXTREME_PERIODS': lines[2].strip(),
        'GROUND_TEMPERATURES': lines[3].strip(),
        'HOLIDAYS_DAYLIGHT_SAVINGS': lines[4].strip(),
        'COMMENTS_1': lines[5].strip(),
        'COMMENTS_2': lines[6].strip(),
        'DATA_PERIODS': lines[7].strip()
    }

    location = headers['LOCATION'].split(',')
    if len(location) >= 10:
        headers['LOCATION'] = {
            'City': location[1].strip(),
            'State': location[2].strip(),
            'Country': location[3].strip(),
            'Data Source': location[4].strip(),
            'WMO': location[5].strip(),
            'Latitude': float(location[6]),
            'Longitude': float(location[7]),
            'Time Zone': float(location[8]),
            'Elevation': float(location[9])
        }

    data = [line.strip().split(',') for line in lines[8:]]
    df = pd.DataFrame(data, columns=columns)

    numeric_columns = [
        'Year', 'Month', 'Day', 'Hour', 'Minute',
        'Dry Bulb Temperature', 'Dew Point Temperature',
        'Relative Humidity', 'Atmospheric Station Pressure',
        'Extraterrestrial Horizontal Radiation',
        'Extraterrestrial Direct Normal Radiation',
        'Horizontal Infrared Radiation Intensity',
        'Global Horizontal Radiation',
        'Direct Normal Radiation', 'Diffuse Horizontal Radiation',
        'Global Horizontal Illuminance',
        'Direct Normal Illuminance', 'Diffuse Horizontal Illuminance',
        'Zenith Luminance', 'Wind Direction', 'Wind Speed',
        'Total Sky Cover', 'Opaque Sky Cover', 'Visibility',
        'Ceiling Height', 'Precipitable Water',
        'Aerosol Optical Depth', 'Snow Depth',
        'Days Since Last Snowfall', 'Albedo',
        'Liquid Precipitation Depth', 'Liquid Precipitation Quantity'
    ]
    for col in numeric_columns:
        df[col] = pd.to_numeric(df[col], errors='coerce')

    df['datetime'] = pd.to_datetime({
        'year': df['Year'],
        'month': df['Month'],
        'day': df['Day'],
        'hour': df['Hour'] - 1,
        'minute': df['Minute']
    })
    df.set_index('datetime', inplace=True)
    return df, headers


def read_epw_for_solar_simulation(epw_file_path):
    """
    Read EPW file specifically for solar simulation purposes.
    Returns (df[DNI,DHI], lon, lat, tz, elevation_m).
    """
    epw_path_obj = Path(epw_file_path)
    if not epw_path_obj.exists() or not epw_path_obj.is_file():
        raise FileNotFoundError(f"EPW file not found: {epw_file_path}")

    with open(epw_path_obj, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    location_line = None
    for line in lines:
        if line.startswith("LOCATION"):
            location_line = line.strip().split(',')
            break
    if location_line is None:
        raise ValueError("Could not find LOCATION line in EPW file.")

    lat = float(location_line[6])
    lon = float(location_line[7])
    tz = float(location_line[8])
    elevation_m = float(location_line[9])

    data_start_index = None
    for i, line in enumerate(lines):
        vals = line.strip().split(',')
        if i >= 8 and len(vals) > 30:
            data_start_index = i
            break
    if data_start_index is None:
        raise ValueError("Could not find start of weather data lines in EPW file.")

    data = []
    for l in lines[data_start_index:]:
        vals = l.strip().split(',')
        if len(vals) < 15:
            continue
        year = int(vals[0])
        month = int(vals[1])
        day = int(vals[2])
        hour = int(vals[3]) - 1
        dni = float(vals[14])
        dhi = float(vals[15])
        timestamp = pd.Timestamp(year, month, day, hour)
        data.append([timestamp, dni, dhi])

    df = pd.DataFrame(data, columns=['time', 'DNI', 'DHI']).set_index('time')
    df = df.sort_index()
    if len(df):
        df['DNI'] = clean_epw_radiation(df['DNI'].to_numpy(), "DNI")
        df['DHI'] = clean_epw_radiation(df['DHI'].to_numpy(), "DHI")
    return df, lon, lat, tz, elevation_m


