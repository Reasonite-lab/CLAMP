# -*- coding: utf-8 -*-
"""Download WorldClim 2.0 tavg_30s.zip to D: with HTTP range resume."""
import os
import time
import urllib.request

URL = "https://geodata.ucdavis.edu/climate/worldclim/2_0/cur/tavg_30s.zip"
DST = r"D:/worldclim2/tavg_30s.zip"


def main():
    os.makedirs(os.path.dirname(DST), exist_ok=True)
    for attempt in range(30):
        pos = os.path.getsize(DST) if os.path.exists(DST) else 0
        try:
            headers = {"User-Agent": "Mozilla/5.0"}
            if pos:
                headers["Range"] = f"bytes={pos}-"
            req = urllib.request.Request(URL, headers=headers)
            with urllib.request.urlopen(req, timeout=90) as r, open(DST, "ab") as f:
                print(f"attempt {attempt}: start at {pos/1e6:.1f} MB", flush=True)
                last = pos
                while True:
                    chunk = r.read(1 << 20)
                    if not chunk:
                        break
                    f.write(chunk)
                    pos += len(chunk)
                    if pos - last >= 100 << 20:
                        print(f"{pos/1e6:.1f} MB", flush=True)
                        last = pos
            print("downloaded", os.path.getsize(DST), flush=True)
            return
        except Exception as e:
            print("retry", attempt, type(e).__name__, str(e)[:100], flush=True)
            time.sleep(5)
    print("FAILED", flush=True)


if __name__ == "__main__":
    main()
