"""What the engine did on ICT's day (part 7): its fills (entry, stop, exit TIME only - no result is read), every order the scan armed on
his side, and, when a traced run is given, the reason labels between two minutes.
    python3 runs/fidelity/day_view.py OUTDIR VARIANT ID [ID ...]
    TRACE=TRACEDIR python3 runs/fidelity/day_view.py OUTDIR VARIANT ID HH:MM HH:MM      (TRACEDIR: a run made with ICT_TRACE=1 after
        python3 runs/ict_replication_2026-11-16/trace_patch.py; labels D / S / P<line> are lines of mentorship/strategy.py, P = a cancel
        of the resting order, f:<key> the funnel, f:fd1:<name> the fd1 counters)
One day in seconds: ICT_DAY=YYYY-MM-DD in the env of rep_run.py cuts every frame to that day and the 60 days before it."""
import os, re, sys
import pandas as pd
out, v = sys.argv[1:3]
args = sys.argv[3:]
win = [a for a in args if re.fullmatch(r"\d\d:\d\d", a)]
ict = pd.read_csv(os.environ.get("ICT_TRADES", "runs/fidelity/ict_trades.csv"), sep="|", dtype=str).fillna("")
m = lambda s: int(s[:2]) * 60 + int(s[3:5])
for tid in [a for a in args if a not in win]:
    x = ict[ict.id == tid].iloc[0]
    print("=" * 100)
    print(tid, x.date, x.sym, x.side, x.t_entry, x.entry, "stop", x.stop, "|", x.setup[:110])
    t = pd.read_csv(f"{out}/trades_{x.sym}_{v}_{x.date[:4]}.csv")
    for r in t[t.date == x.date].itertuples():
        print(f"  FILL {r.side:5s} {r.session:5s} {r.setup:12s} {str(r.entry_kind):12s} armed {str(r.armed)[11:16]} fill {str(r.entry_time)[11:16]} @ {r.entry:.2f} "
              f"stop {r.stop:.2f} out {str(r.exit_time)[11:16]} adds {r.n_adds}")
    try:
        o = pd.read_csv(f"{out}/orders_{x.sym}_{v}_{x.date[:4]}.csv")
        for r in o[o.day == x.date].itertuples():
            print(f"  ORD  {'long' if r.side > 0 else 'short':5s} {r.armed} {str(r.setup):12s} {str(r.entry_kind):12s} @ {r.entry:.2f} stop {r.stop:.2f}")
    except FileNotFoundError:
        pass
    if len(win) == 2 and os.environ.get("TRACE"):
        tr = pd.read_csv(f"{os.environ['TRACE']}/trace_{x.sym}_{v}_{x.date[:4]}.csv")
        sg = 1 if x.side == "long" else -1
        d = tr[(tr.day == x.date) & (tr.t >= m(win[0])) & (tr.t <= m(win[1])) & (tr.side.isin([sg, 0]))].sort_values("t")
        src = open("mentorship/strategy.py").read().split("\n")
        runs = []
        for r in d.itertuples():
            key = (r.session, r.label)
            if runs and runs[-1][0] == key and r.t - runs[-1][2] <= 1:
                runs[-1][2] = r.t
            else:
                runs.append([key, r.t, r.t])
        for (ses, lab), t0, t1 in runs:
            txt = ""
            if lab[0] in "DSP" and lab[1:].isdigit():
                n = int(lab[1:])
                txt = src[n - 1].strip()[:110]
                if lab[0] != "P" and not txt.startswith(("if", "elif")):
                    txt = src[n - 2].strip()[:90] + " :: " + txt[:60]
            print(f"  {t0 // 60:02d}:{t0 % 60:02d}-{t1 // 60:02d}:{t1 % 60:02d} {str(ses):6s} {lab:22s} {txt}")
