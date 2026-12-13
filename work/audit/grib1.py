# -*- coding: utf-8 -*-
"""Minimal GRIB1 reader for the two ERA-40 subsets used by the audit.

Supports grid-point data with simple packing (the only packing present in the
two files), lat/lon regular grids (GDS type 0) and regular Gaussian grids
(GDS type 4).
"""
import struct
import numpy as np


def ibm_float(b):
    """Decode a 4-byte IBM (base-16) floating point number."""
    if b == b"\x00\x00\x00\x00":
        return 0.0
    sign = -1.0 if b[0] & 0x80 else 1.0
    exp = (b[0] & 0x7F) - 64
    mant = int.from_bytes(b[1:4], "big")
    return sign * (mant / 16777216.0) * (16.0 ** exp)


def _s24(b):
    v = int.from_bytes(b, "big")
    return -(v & 0x7FFFFF) if v & 0x800000 else v


def _s16(b):
    """GRIB1 stores 2-byte signed values as sign-magnitude, not two's complement."""
    v = int.from_bytes(b, "big")
    return -(v & 0x7FFF) if v & 0x8000 else v


def _u24(b):
    return int.from_bytes(b, "big")


def gaussian_latitudes(nj):
    """nj latitudes of a regular Gaussian grid (nj even): zeros of P_nj."""
    x, _ = np.polynomial.legendre.leggauss(nj)
    return np.degrees(np.arcsin(x))[::-1]


class Grid:
    def __init__(self, gds):
        self.raw = gds
        self.nv = gds[3]
        self.pv = gds[4]
        self.type = gds[5]
        self.ni = struct.unpack(">H", gds[6:8])[0]
        self.nj = struct.unpack(">H", gds[8:10])[0]
        self.la1 = _s24(gds[10:13]) / 1000.0
        self.lo1 = _s24(gds[13:16]) / 1000.0
        self.la2 = _s24(gds[17:20]) / 1000.0
        self.lo2 = _s24(gds[20:23]) / 1000.0
        self.di = struct.unpack(">H", gds[23:25])[0] / 1000.0
        self.n = struct.unpack(">H", gds[25:27])[0]   # Gaussian N (type 4) or Dj*1000 (type 0)
        self.scan = gds[27]
        if self.type == 0:
            self.lats = np.linspace(self.la1, self.la2, self.nj)
            self.lons = self._lons()
            self.lats = ((self.lats + 180) % 360) - 180
        elif self.type == 4:
            self.lats = gaussian_latitudes(self.nj)
            self.lons = self._lons()
        else:
            raise NotImplementedError(f"GDS type {self.type}")
        self.lons = (self.lons + 360) % 360

    def _lons(self):
        # GDS increments are rounded to millidegrees; global grids use 360/ni
        if abs(self.ni * self.di - 360.0) < 0.5:
            step = 360.0 / self.ni
        else:
            step = (self.lo2 - self.lo1) / (self.ni - 1)
        return (self.lo1 + step * np.arange(self.ni)) % 360.0


class Message:
    __slots__ = ("path", "offset", "table", "center", "param", "level_type",
                 "level", "year", "month", "day", "decimal", "grid", "values")

    def __repr__(self):
        return (f"<Msg param={self.param} lev={self.level}({self.level_type}) "
                f"{self.year}-{self.month:02d} grid={self.grid.type}>")


def iter_messages(path, keep_grid=True):
    data = open(path, "rb").read()
    off = 0
    n = len(data)
    while off + 8 <= n:
        if data[off:off + 4] != b"GRIB":
            # tolerate a trailing 7777 / padding
            nxt = data.find(b"GRIB", off + 1)
            if nxt < 0:
                break
            off = nxt
            continue
        total = _u24(data[off + 4:off + 7])
        p = off + 8
        pds_len = _u24(data[p:p + 3])
        pds = data[p:p + pds_len]
        m = Message()
        m.path = path
        m.offset = off
        m.table = pds[3]
        m.center = pds[4]
        m.param = pds[8]
        m.level_type = pds[9]
        m.level = struct.unpack(">H", pds[10:12])[0]
        yy = pds[12]
        century = pds[24]
        m.year = (century - 1) * 100 + yy if century else 1900 + yy
        m.month = pds[13]
        m.day = pds[14]
        # decimal scale factor: signed 2 bytes at octets 27-28 (0-based 26:28)
        d = _s16(pds[26:28])
        m.decimal = d

        q = p + pds_len
        gds = None
        if pds[7] & 0x80:
            gds_len = _u24(data[q:q + 3])
            gds = data[q:q + gds_len]
            q += gds_len
        bds_len = _u24(data[q:q + 3])
        bds = data[q:q + bds_len]
        m.grid = Grid(gds)

        flags = bds[3]
        if flags & 0x10:
            raise NotImplementedError("BDS additional flags")
        e = _s16(bds[4:6])
        r = ibm_float(bds[6:10])
        bits = bds[10]
        count = m.grid.ni * m.grid.nj
        nbytes = (bits * count + 7) // 8
        payload = bds[11:11 + nbytes]
        if bits == 16:
            x = np.frombuffer(payload, dtype=">u2", count=count).astype(np.float64)
        elif bits == 8:
            x = np.frombuffer(payload, dtype="u1", count=count).astype(np.float64)
        elif bits == 0:
            x = np.zeros(count)
        else:
            # generic bit unpacking
            x = np.zeros(count)
            acc = 0
            nb = 0
            idx = 0
            for byte in payload:
                acc = (acc << 8) | byte
                nb += 8
                while nb >= bits and idx < count:
                    nb -= bits
                    x[idx] = (acc >> nb) & ((1 << bits) - 1)
                    idx += 1
            x = x[:idx]
        m.values = (r + x * (2.0 ** e)) * (10.0 ** (-m.decimal))
        yield m
        off += total


def index_of(grid, lat, lon, tol=1e-6):
    i = int(np.argmin(np.abs(grid.lats - lat)))
    j = int(np.argmin(np.abs(((grid.lons - lon + 180) % 360) - 180)))
    if abs(grid.lats[i] - lat) > tol or abs(((grid.lons[j] - lon + 180) % 360) - 180) > tol:
        raise ValueError(f"grid point not found for {lat},{lon}: nearest {grid.lats[i]},{grid.lons[j]}")
    return i, j


def value_at(grid, values, lat, lon):
    i, j = index_of(grid, lat, lon)
    return values.reshape(grid.nj, grid.ni)[i, j]
