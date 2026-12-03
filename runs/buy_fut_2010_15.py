"""Buy true CME ES / NQ / YM 1-minute futures bars for 2010-09-01 to 2015-12-31 (Databento GLBX.MDP3, ohlcv-1m).

Approved by Mase 2026-12-03 08:08 UTC ("Buy it") at the quote of $21.59 against $22.48 of credit:
  front   ES.v.0 / NQ.v.0 / YM.v.0 (volume-rolled front contract, what we hold for 2016-26), 2010-09-01 to 2016-01-01: $19.07
  windows the NEXT contract for the 14 days before each quarterly expiry from September 2010 to December 2015
          (66 windows; the same construction as runs/buy_es_roll_2019-26.py, for the CME-date roll fix): $2.52

    .venv\\Scripts\\python.exe runs\\buy_fut_2010_15.py            # re-quote only, spends nothing
    .venv\\Scripts\\python.exe runs\\buy_fut_2010_15.py --buy      # re-quote, then download (spends credit)

Re-quotes every request first and STOPS if what is still to buy costs more than CAP. A file that already exists is
never bought again, so the run can be repeated after a dropped connection. The key is read from DATABENTO_API_KEY (the
environment, else the user's registry) and never printed.
"""
import datetime as dt
import json
import os
import sys

CAP = 22.00
DATASET, SCHEMA = "GLBX.MDP3", "ohlcv-1m"
START, END = "2010-09-01", "2016-01-01"
ROOTS = ["ES", "NQ", "YM"]
FRONT_DIR = os.path.join("data", "databento_extra", "fut_2010-15")
ROLL_DIR = os.path.join("data", "databento_extra", "roll_next_2010-15")
MONTH = {3: "H", 6: "M", 9: "U", 12: "Z"}


def key() -> str:
    k = os.environ.get("DATABENTO_API_KEY")
    if not k:
        import winreg
        k = winreg.QueryValueEx(winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment"), "DATABENTO_API_KEY")[0]
    return k


def third_friday(y: int, m: int) -> dt.date:
    d = dt.date(y, m, 15)
    return d + dt.timedelta((4 - d.weekday()) % 7)


def requests() -> list[tuple[str, dict]]:
    """(path, request) for every file of the approved set."""
    out = []
    for r in ROOTS:
        out.append((os.path.join(FRONT_DIR, f"{r}_ohlcv1m_2010-09_2015.dbn.zst"),
                    dict(dataset=DATASET, symbols=[f"{r}.v.0"], stype_in="continuous", schema=SCHEMA, start=START, end=END)))
    for y in range(2010, 2016):
        for m in (3, 6, 9, 12):
            f = third_friday(y, m)
            if f < dt.date(2010, 9, 1):
                continue
            ny, nm = (y, m + 3) if m < 12 else (y + 1, 3)
            a, b = f - dt.timedelta(14), f + dt.timedelta(1)
            for r in ROOTS:
                sym = f"{r}{MONTH[nm]}{ny % 10}"
                out.append((os.path.join(ROLL_DIR, f"{sym}{ny}_{a}_{b}.ohlcv1m.dbn.zst"),
                            dict(dataset=DATASET, symbols=[sym], stype_in="raw_symbol", schema=SCHEMA, start=a.isoformat(), end=b.isoformat())))
    return out


def main() -> None:
    import databento as db
    c = db.Historical(key())
    reqs = requests()
    assert len(reqs) == 3 + 66, len(reqs)
    todo = [(p, k) for p, k in reqs if not os.path.exists(p)]
    costs = [c.metadata.get_cost(**k) for _, k in todo]
    tot = sum(costs)
    print(f"files in the set {len(reqs)}, already here {len(reqs) - len(todo)}, to buy {len(todo)}, re-quote ${tot:.4f} (cap ${CAP:.2f})", flush=True)
    if tot > CAP:
        sys.exit("re-quote is over the cap: nothing bought")
    if "--buy" not in sys.argv:
        print("quote only (add --buy to download)")
        return
    os.makedirs(FRONT_DIR, exist_ok=True)
    os.makedirs(ROLL_DIR, exist_ok=True)
    spent, log = 0.0, []
    for (p, k), cost in zip(todo, costs):
        tmp = p + ".part"
        c.timeseries.get_range(**k, path=tmp)
        n = len(db.DBNStore.from_file(tmp).to_df())
        os.replace(tmp, p)
        spent += cost
        log.append(dict(path=p.replace(os.sep, "/"), symbols=k["symbols"], start=k["start"], end=k["end"], records=n, cost=round(cost, 4)))
        print(f"bought {p}: {n} records, ${cost:.4f} (running ${spent:.4f})", flush=True)
    with open(os.path.join(FRONT_DIR, f"manifest_{dt.datetime.now(dt.timezone.utc):%Y%m%dT%H%M%SZ}.json"), "w") as fh:
        json.dump(dict(quoted=round(tot, 4), files=log), fh, indent=1)
    print(f"done: {len(log)} files, ${spent:.4f} at the quoted prices", flush=True)


if __name__ == "__main__":
    main()
