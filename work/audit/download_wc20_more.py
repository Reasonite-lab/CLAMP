# -*- coding: utf-8 -*-
"""Download WorldClim 2.0 prec_30s.zip and vapr_30s.zip to D: with resume."""
import os
import time
import urllib.request

FILES = [
    ("https://geodata.ucdavis.edu/climate/worldclim/2_0/cur/prec_30s.zip", r"D:/worldclim2/prec_30s.zip"),
    ("https://geodata.ucdavis.edu/climate/worldclim/2_0/cur/vapr_30s.zip", r"D:/worldclim2/vapr_30s.zip"),
]


def fetch(url, dst):
    for attempt in range(40):
        pos = os.path.getsize(dst) if os.path.exists(dst) else 0
        try:
            headers = {"User-Agent": "Mozilla/5.0"}
            if pos:
                headers["Range"] = f"bytes={pos}-"
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=90) as r, open(dst, "ab") as f:
                print(f"{os.path.basename(dst)}: start {pos/1e6:.1f} MB", flush=True)
                last = pos
                while True:
                    chunk = r.read(1 << 20)
                    if not chunk:
                        break
                    f.write(chunk)
                    pos += len(chunk)
                    if pos - last >= 100 << 20:
                        print(f"{os.path.basename(dst)}: {pos/1e6:.1f} MB", flush=True)
                        last = pos
            print(f"{os.path.basename(dst)}: done {os.path.getsize(dst)}", flush=True)
            return
        except Exception as e:
            print("retry", attempt, type(e).__name__, str(e)[:80], flush=True)
            time.sleep(5)
    print("FAILED", dst, flush=True)


def main():
    for url, dst in FILES:
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        fetch(url, dst)


if __name__ == "__main__":
    main()
