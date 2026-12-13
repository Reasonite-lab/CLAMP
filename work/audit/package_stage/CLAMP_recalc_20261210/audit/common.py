# -*- coding: utf-8 -*-
"""Shared helpers for the CLAMP audit.

Reads the two workbook versions, the station source file and the docx.
Nothing here writes to the original deliverables.
"""
import os
import math
import openpyxl

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUTDIR = os.path.join(ROOT, "outputs", "clamp_hainan")
V1 = os.path.join(OUTDIR, "海南样点_CLAMP复算.xlsx")
V2 = os.path.join(OUTDIR, "海南样点_CLAMP复算_20261203.xlsx")
STATION = os.path.join(ROOT, "work", "1-气象站数据格式.xlsx")
DOCX = os.path.join(OUTDIR, "海南样点_CLAMP气候参数计算详解.docx")
AUDIT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(AUDIT_DIR, "data")

SITES = [
    "Hainan Island 1",
    "Hainan Island 2",
    "Hainan Island 3",
    "Hainan Island 4",
    "Hainan Island 5",
    "Hainan Island - Mangrove",
]
SITE_CODES = [105, 106, 107, 108, 109, 104]

# 逐月计算 column numbers (1-based)
COL = dict(name=2, month=3, alt=4, gralt=5, tavg=6, prec=7, vapr=8,
           gamma=9, p=10, tcorr=11, es=12, e=13, rh=14, sh=15, h0=16,
           q3=17, pe=18, he=19)


def load(path):
    """Return (values_workbook, formula_workbook)."""
    return (openpyxl.load_workbook(path, data_only=True),
            openpyxl.load_workbook(path, data_only=False))


def num(x):
    if x is None:
        return None
    if isinstance(x, (int, float)):
        return float(x)
    return None


def monthly_inputs(ws, site_index):
    """Static inputs of one site block: D, E, F, G, H, I, R, S."""
    r0 = 7 + 12 * site_index
    out = []
    for m in range(12):
        r = r0 + m
        d = {}
        for key in ("name", "month", "alt", "gralt", "tavg", "prec", "vapr",
                    "gamma", "pe", "he"):
            d[key] = ws.cell(row=r, column=COL[key]).value
        d["row"] = r
        out.append(d)
    return out


def monthly_outputs(ws, site_index):
    """Cached/computed columns J..Q of one site block."""
    r0 = 7 + 12 * site_index
    out = []
    for m in range(12):
        r = r0 + m
        d = {"row": r}
        for key, col in (("p", COL["p"]), ("tcorr", COL["tcorr"]),
                         ("es", COL["es"]), ("e", COL["e"]),
                         ("rh", COL["rh"]), ("sh", COL["sh"]),
                         ("h0", COL["h0"]), ("q3", COL["q3"])):
            d[key] = num(ws.cell(row=r, column=col).value)
        out.append(d)
    return out


def agg_values(ws, row):
    """Columns G..R of a 试算对照 row (MAT..ENTHAL)."""
    keys = ["gralt", "mat", "wmmt", "cmmt", "growseas", "gsp", "mmgsp",
            "wet", "dry", "rh", "sh", "enthal"]
    out = {}
    for key, col in zip(keys, range(7, 19)):
        v = ws.cell(row=row, column=col).value
        out[key] = v if isinstance(v, str) else num(v)
    return out


def close(a, b, atol=1e-9, rtol=1e-12):
    if a is None or b is None:
        return a is b
    return abs(a - b) <= atol + rtol * abs(b)


class Cmp:
    """Collects cell-level comparisons and writes a CSV."""

    def __init__(self):
        self.rows = []

    def add(self, scope, cell, expected, actual, note=""):
        if isinstance(expected, str) or isinstance(actual, str):
            ok = expected == actual
            diff = ""
        else:
            ok = close(actual, expected) if (actual is not None and expected is not None) else (actual is expected)
            diff = "" if (actual is None or expected is None) else f"{actual - expected:+.3e}"
        self.rows.append(dict(scope=scope, cell=cell, expected=expected,
                              actual=actual, diff=diff,
                              status="OK" if ok else "DIFF", note=note))
        return ok

    def summary(self, scope=None):
        sel = [r for r in self.rows if scope is None or r["scope"] == scope]
        bad = [r for r in sel if r["status"] != "OK"]
        return len(sel), bad

    def write(self, path):
        import csv
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=["scope", "cell", "expected", "actual", "diff", "status", "note"])
            w.writeheader()
            for r in self.rows:
                w.writerow(r)
