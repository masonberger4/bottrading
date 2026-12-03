"""QUOTE ONLY: what option-chain history would cost on Databento. Spends nothing and downloads nothing.

    .venv\\Scripts\\python.exe runs\\quote_options.py

Every call is a free metadata call (get_cost, get_billable_size, get_dataset_range, list_schemas). There is no
download call in this file. The key is read from DATABENTO_API_KEY (the environment, else the user's registry) and is
never printed. Output: one line per request, then a JSON block.

Why these requests (profit lane P6, PREREG_P6.md): Cboe's free index files cannot test verticals, calendars, other
strikes or options on ES / NQ futures. That needs, per option and day, a price that could be traded (settlement or
closing quotes) plus the contract definitions (strike, expiry, put or call).
"""
import datetime as dt
import json
import os
import sys

TODAY = dt.date.today().isoformat()
PERIODS = {"2010-13": ("2010-06-06", "2014-01-01"), "2019-22": ("2019-01-01", "2023-01-01"),
           "2014-18": ("2014-01-01", "2019-01-01"), "2023-now": ("2023-01-01", TODAY)}
# CME roots: ES = quarterly, EW = end of month, EW1..EW4 = Friday weeklies (EW3 is the third Friday of the months
# between quarters). NQ = quarterly, QNE = end of month, QN1..QN4 = Friday weeklies.
GROUPS = {
    "ES monthly cycle (ES + EW3)": ["ES.OPT", "EW3.OPT"],
    "ES all Friday + month-end (ES, EW, EW1-4)": ["ES.OPT", "EW.OPT", "EW1.OPT", "EW2.OPT", "EW3.OPT", "EW4.OPT"],
    "NQ monthly cycle (NQ + QN3)": ["NQ.OPT", "QN3.OPT"],
    "NQ all Friday + month-end (NQ, QNE, QN1-4)": ["NQ.OPT", "QNE.OPT", "QN1.OPT", "QN2.OPT", "QN3.OPT", "QN4.OPT"],
}
GLBX_SCHEMAS = ["definition", "statistics", "ohlcv-1d", "ohlcv-1h", "ohlcv-1m", "bbo-1m", "tbbo"]
OPRA_GROUPS = {"SPX index options": ["SPX.OPT"], "SPXW weeklies": ["SPXW.OPT"], "XSP mini index": ["XSP.OPT"], "SPY": ["SPY.OPT"]}
OPRA_SCHEMAS = ["definition", "statistics", "ohlcv-1d", "cbbo-1m"]


def key() -> str:
    k = os.environ.get("DATABENTO_API_KEY")
    if not k:
        import winreg
        k = winreg.QueryValueEx(winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment"), "DATABENTO_API_KEY")[0]
    return k


def main() -> None:
    import databento as db
    c = db.Historical(key())
    out = {"asked": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "ranges": {}, "schemas": {}, "quotes": []}
    for ds in ("GLBX.MDP3", "OPRA.PILLAR"):
        try:
            out["ranges"][ds] = c.metadata.get_dataset_range(dataset=ds)
            out["schemas"][ds] = c.metadata.list_schemas(dataset=ds)
        except Exception as e:                                                  # no access to the dataset: say so
            out["ranges"][ds] = f"ERROR {type(e).__name__}: {str(e)[:200]}"
    print("ranges:", json.dumps(out["ranges"], default=str))
    print("schemas:", json.dumps(out["schemas"], default=str))

    def ask(ds, label, symbols, schema, pname, start, end):
        row = dict(dataset=ds, group=label, schema=schema, period=pname, start=start, end=end)
        try:
            kw = dict(dataset=ds, symbols=symbols, stype_in="parent", schema=schema, start=start, end=end)
            row["usd"] = round(float(c.metadata.get_cost(**kw)), 2)
            row["gb"] = round(float(c.metadata.get_billable_size(**kw)) / 1e9, 3)
        except Exception as e:
            row["error"] = f"{type(e).__name__}: {str(e)[:160]}"
        out["quotes"].append(row)
        print(f"{ds:12s} {label:44s} {schema:11s} {pname:9s} "
              + (f"${row['usd']:>9.2f}  {row['gb']:>9.3f} GB" if "usd" in row else row["error"]), flush=True)

    for label, syms in GROUPS.items():
        for schema in GLBX_SCHEMAS:
            for pname, (a, z) in PERIODS.items():
                ask("GLBX.MDP3", label, syms, schema, pname, a, z)
    if not str(out["ranges"].get("OPRA.PILLAR", "ERROR")).startswith("ERROR"):
        for label, syms in OPRA_GROUPS.items():
            for schema in OPRA_SCHEMAS:
                for pname in ("2019-22", "2014-18", "2023-now"):
                    a, z = PERIODS[pname]
                    ask("OPRA.PILLAR", label, syms, schema, pname, a, z)
    print("JSON_BEGIN")
    print(json.dumps(out, default=str))
    print("JSON_END")


if __name__ == "__main__":
    sys.exit(main())
