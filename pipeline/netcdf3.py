# SPDX-FileCopyrightText: 2026 cyamanlar
# SPDX-License-Identifier: LicenseRef-cyamanlar-All-Rights-Reserved
"""Read classic NetCDF files (format CDF-1 and CDF-2) with numpy only.

The daily CAMS downloads use this format. The usual reader (netCDF4) needs a
compiled library that Windows can block, which would stop the live forecast.
This small reader has no compiled parts beyond numpy. It covers what the live
forecast needs: whole variables, fill values, scale factor and offset.
"""
from pathlib import Path

import numpy as np

TYPES = {1: ">i1", 2: "S1", 3: ">i2", 4: ">i4", 5: ">f4", 6: ">f8"}
DIMENSION, VARIABLE, ATTRIBUTE = 10, 11, 12


def read_netcdf3(path: Path) -> dict[str, np.ndarray]:
    """All numeric variables of the file by name, missing values as NaN."""
    buf = Path(path).read_bytes()
    if buf[:3] != b"CDF" or buf[3] not in (1, 2):
        raise ValueError(f"{path} is not a classic NetCDF file")
    offset_type = ">i4" if buf[3] == 1 else ">i8"
    pos = 4

    def number(kind: str = ">i4") -> int:
        nonlocal pos
        value = int(np.frombuffer(buf, kind, 1, pos)[0])
        pos += np.dtype(kind).itemsize
        return value

    def padded(n_bytes: int) -> bytes:
        nonlocal pos
        raw = buf[pos:pos + n_bytes]
        pos += n_bytes + (-n_bytes % 4)
        return raw

    def name() -> str:
        return padded(number()).decode("utf-8")

    def count(expected: int) -> int:
        tag, n = number(), number()
        if tag not in (0, expected):
            raise ValueError(f"{path}: damaged header")
        return n

    def attributes() -> dict:
        found = {}
        for _ in range(count(ATTRIBUTE)):
            key, kind, n = name(), TYPES[number()], number()
            raw = padded(n * np.dtype(kind).itemsize)
            found[key] = raw if kind == "S1" else np.frombuffer(raw, kind)
        return found

    records = number()
    dims = [(name(), number()) for _ in range(count(DIMENSION))]
    attributes()  # global ones, not needed
    variables = []
    for _ in range(count(VARIABLE)):
        key = name()
        shape = [dims[number()][1] for _ in range(number())]
        attrs, kind = attributes(), TYPES[number()]
        size, begin = number(), number(offset_type)
        variables.append((key, shape, attrs, kind, size, begin))

    record_vars = [v for v in variables if v[1] and v[1][0] == 0]
    # a single record variable is stored without padding between records
    step = (sum(v[4] for v in record_vars) if len(record_vars) != 1 else
            int(np.prod(record_vars[0][1][1:])) * np.dtype(record_vars[0][3]).itemsize)
    if record_vars and records < 0:
        raise ValueError(f"{path}: unknown number of records")

    out = {}
    for key, shape, attrs, kind, _, begin in variables:
        if kind == "S1":
            continue
        if shape and shape[0] == 0:
            n = int(np.prod(shape[1:]))
            parts = [np.frombuffer(buf, kind, n, begin + r * step) for r in range(records)]
            data = np.concatenate(parts) if parts else np.empty(0, kind)
            shape = [records, *shape[1:]]
        else:
            data = np.frombuffer(buf, kind, int(np.prod(shape)), begin)
        data = data.reshape(shape).astype(np.dtype(kind).newbyteorder("="))
        missing = [attrs[a][0] for a in ("_FillValue", "missing_value") if a in attrs and not isinstance(attrs[a], bytes)]
        scaled = "scale_factor" in attrs or "add_offset" in attrs
        if missing or scaled:
            gaps = np.isin(data, missing)
            data = data.astype(float if scaled or data.dtype.kind == "i" else data.dtype)
            if scaled:
                data = data * float(attrs.get("scale_factor", [1])[0]) + float(attrs.get("add_offset", [0])[0])
            data[gaps] = np.nan
        out[key] = data
    return out
