"""Profit lane O1 (stocks in play): a small rate-limited client for Alpaca's historical market DATA API.

DATA ONLY. This module never calls an order endpoint; it only GETs https://data.alpaca.markets/v2/stocks/{bars,
trades,quotes} and the read-only asset list. The key is read from the environment or from an untracked file OUTSIDE
the repository (default /home/user/.secrets/alpaca.env, two lines APCA_API_KEY_ID=..., APCA_API_SECRET_KEY=...).
It is never written to a log, a result file or a commit.

Free plan facts (checked 2026-12-03 with Mase's paper-account key): feed=sip history from 2016-01-04, bars, trades
and quotes all answer; 200 requests a minute; 10,000 rows a page; unknown symbols are silently left out of a
multi-symbol answer; a dead ticker (TWX, YHOO, LNKD) still answers under its old symbol; a renamed company answers
under its CURRENT symbol only (FB gives nothing, META gives 2016 on).
"""
from __future__ import annotations

import json
import os
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

DATA = "https://data.alpaca.markets/v2/stocks"
KEYFILE = Path(os.environ.get("ALPACA_ENV_FILE", "/home/user/.secrets/alpaca.env"))
PER_MIN = int(os.environ.get("ALPACA_PER_MIN", "185"))    # under the plan's 200 a minute; share it between processes


def _keys():
    k, s = os.environ.get("APCA_API_KEY_ID"), os.environ.get("APCA_API_SECRET_KEY")
    if not (k and s) and KEYFILE.exists():
        kv = dict(l.strip().split("=", 1) for l in KEYFILE.read_text().splitlines() if "=" in l)
        k, s = kv.get("APCA_API_KEY_ID"), kv.get("APCA_API_SECRET_KEY")
    if not (k and s):
        raise RuntimeError(f"no Alpaca data key: set APCA_API_KEY_ID / APCA_API_SECRET_KEY or write {KEYFILE}")
    return k, s


class _Bucket:
    """At most PER_MIN calls in any 60 seconds, shared by all threads of the process.

    If ALPACA_RATE_FILE names a file holding a number, that number replaces PER_MIN and is re-read every 20 seconds,
    so the plan's 200 a minute can be re-divided between running downloads without restarting them.
    """

    def __init__(self, per_min: int):
        self.gap, self.lock, self.next = 60.0 / per_min, threading.Lock(), 0.0
        self.file, self.read_at = os.environ.get("ALPACA_RATE_FILE"), 0.0

    def wait(self):
        with self.lock:
            now = time.monotonic()
            if self.file and now - self.read_at > 20.0:
                self.read_at = now
                try:
                    self.gap = 60.0 / max(1.0, float(Path(self.file).read_text().strip()))
                except (OSError, ValueError):
                    pass
            t = max(now, self.next)
            self.next = t + self.gap
        if t > now:
            time.sleep(t - now)


_BUCKET = _Bucket(PER_MIN)
_HDR = None


def get(path: str, params: dict, tries: int = 8) -> dict:
    """One GET of DATA + path. Retries 429 and server errors with a back-off."""
    global _HDR
    if _HDR is None:
        k, s = _keys()
        _HDR = {"APCA-API-KEY-ID": k, "APCA-API-SECRET-KEY": s, "Accept": "application/json"}
    url = DATA + path + "?" + urllib.parse.urlencode({k: v for k, v in params.items() if v is not None})
    last = None
    for i in range(tries):
        _BUCKET.wait()
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=_HDR), timeout=90) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code}"
            if e.code in (400, 401, 403, 404, 422):
                raise RuntimeError(f"{last} {e.read()[:200]!r} for {path} {params.get('symbols', '')[:60]}") from None
            time.sleep(min(60.0, 3.0 * (i + 1)))
        except Exception as e:                                           # noqa: BLE001
            last = repr(e)[:200]
            time.sleep(min(60.0, 3.0 * (i + 1)))
    raise RuntimeError(f"gave up on {path}: {last}")


def pages(kind: str, symbols, start: str, end: str, **kw):
    """Every page of a multi-symbol bars / trades / quotes request; yields (symbol, row dict)."""
    params = {"symbols": ",".join(symbols) if not isinstance(symbols, str) else symbols, "start": start, "end": end,
              "limit": 10000, "feed": "sip"}
    params.update(kw)
    while True:
        j = get("/" + kind, params)
        for s, rows in (j.get(kind) or {}).items():
            for r in rows:
                yield s, r
        tok = j.get("next_page_token")
        if not tok:
            return
        params["page_token"] = tok
