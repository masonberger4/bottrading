"""Variant list for the ranking / selection switch screen (2026-11-30).
Every variant has the week rule off (week_done_on_draw='off'), as in the PR #80 / #95 switch runs, so there are
enough trades to judge. Each variant names its matched base (same settings without the switch under test).
    python variants.py            -> prints  name<TAB>base<TAB>dict   (and checks every dict builds a Params)
    python variants.py --args     -> the name="dict(...)" arguments for runs/bt/run.py
"""
import sys
W = dict(week_done_on_draw="off")
POST = dict(ob_entry="post_mss", draw_lock="off", htf_resist_cap=False)        # study.SM_POST: the FVG-after-the-shift entry the pick switches act on
BASES = {
    "W": W,                                   # engine defaults, week rule off (the saved wd_off run)
    "WP": dict(W, **POST),                    # + FVG entry after the shift, both sides scanned
    "WB": dict(W, ob_entry="both"),           # order block before the break and FVG after it
    "WC": dict(W, htf_bias="combo"),          # + the combined daily bias
    "WT": dict(W, htf_bias="combo", **POST),  # study._TP_TBL
    "WTn": dict(W, htf_bias="combo", bias_neutral="both", **POST),
}
V = {}          # name -> (base, dict)
def add(name, base, **kw):
    V[name] = (base, dict(BASES[base], **kw))

# 1. which gap is the entry (after the shift)
add("fvg_first", "WP", fvg_pick="first")
add("fvg_2022", "WP", fvg_pick="2022")
add("fvg_2022_liveeq", "WP", fvg_pick="2022", m2_live_eq=True)
add("fvg_2022_runup", "WP", fvg_pick="2022", m2_anchor="runup")
add("fvg_2022_m2stop", "WP", fvg_pick="2022", stop_mode="m2_auto")
add("fvg_2022_multitf", "WP", fvg_pick="2022", leg_tfs=(15, 5, 4, 3, 2))
add("converge", "WP", converge_rank=True)
add("converge_first", "WP", converge_rank=True, fvg_pick="first")
add("both_fvg_first", "WB", fvg_pick="first")
add("both_unicorn_off", "WB", unicorn_pref=False)
add("both_converge", "WB", converge_rank=True)
# 2. which array is the entry (entry_arrays, their order, entry_pick)
ONE = {"ob": {}, "breaker": {}, "ote": {}, "wick_ce": {}, "vi": {}, "reclaimed_ob": {}, "cons_ob_open": dict(cons_ob_open=True), "bpr_ce": {}, "ob_post": {},
       "htf": dict(htf_entry_array="tag"), "mitigation": dict(htf_bias="combo"), "ob_secondary": {}, "propulsion": {}, "last_offer": {}, "or_ref": {}, "broken_wick_ce": {}, "vi_ob": {}}
for k, extra in ONE.items():
    add(f"arr_{k}", "WT" if k == "mitigation" else "WP", entry_arrays=(k,), **extra)
ALL6 = ("ob", "breaker", "ote", "wick_ce", "vi", "reclaimed_ob")
add("arr_all6", "WP", entry_arrays=ALL6)
add("arr_all6_shallow", "WP", entry_arrays=ALL6, entry_pick="shallowest_unused")
for k in ("breaker", "ote", "wick_ce", "vi", "reclaimed_ob"):
    add(f"arr_all6_{k}_1st", "WP", entry_arrays=ALL6, entry_arrays_order=(k,))
add("arr_vi_ob", "WP", entry_arrays=("vi", "ob"))
add("arr_obvibrk", "WP", entry_arrays=("ob", "vi", "breaker"))
add("arr_obvibrk_shallow", "WP", entry_arrays=("ob", "vi", "breaker"), entry_pick="shallowest_unused")
add("arr_mit_brk_order", "WT", entry_arrays=("mitigation", "breaker"), entry_arrays_order=("mitigation", "breaker"))
# 3. how many timeframes must agree at the entry
for n in (2, 3, 4):
    add(f"conf_{n}tf", "W", conf_min_n=n)
    add(f"post_conf_{n}tf", "WP", conf_min_n=n)
# 4. which level is the draw / target
add("pool_rank", "W", pool_rank=True, rel_tfs=(60, 240))
add("pool_rank_nolock", "WP", pool_rank=True, pool_rank_reach=4.0, rel_tfs=(60,))
add("pool_rank_tfpools", "W", tf_lookback={"D": 252, "4h": 63, "1h": 15, "15m": 4}, tf_pools=True, pool_rank=True, rel_tfs=(60, 240))
add("lock_ordered", "W", draw_lock_pick="ordered")
add("lock_largest", "W", draw_lock_pick="largest")
add("confl_rank", "W", confl_rank=True, confl_tol_frac=0.001)
add("post_confl_rank", "WP", confl_rank=True, confl_tol_frac=0.001)
# 5. higher-timeframe bias: which reading, which timeframe ranks first
for m in ("react", "draw", "pd", "combo", "flip"):
    add(f"bias_{m}", "W", htf_bias=m)
    add(f"post_bias_{m}", "WP", htf_bias=m)
add("bias_combo_both", "WC", bias_neutral="both")
add("bias_tf_W", "WC", htf_bias_tf="W")
add("bias_tf_M", "WC", htf_bias_tf="M")
add("bias_tf_M_rank", "WC", htf_bias_tf="M", htf_rank_tf=True)
add("monthly_arrays", "WC", htf_monthly_arrays=True)
add("monthly_arrays_tgt", "WC", htf_monthly_arrays=True, htf_targets=("15m", "1h", "4h", "D", "W", "M"))
add("post_bias_tf_M_rank", "WT", htf_bias_tf="M", htf_rank_tf=True)
add("post_monthly_tgt", "WT", htf_monthly=True, htf_targets=("15m", "1h", "4h", "D", "W", "M"))
add("post_monthly_frame_conv", "WT", monthly_ohlc=True, monthly_frame=True, converge_rank=True)
for b in ("WP", "WB", "WC", "WT"):
    V[b] = ("W", BASES[b])

if __name__ == "__main__":
    if "--args" in sys.argv:
        print("\n".join(f'{n}={d!r}' for n, (b, d) in V.items()))
    else:
        sys.path.insert(0, ".")
        from mentorship.strategy import Params
        for n, (b, d) in V.items():
            try:
                Params(**d); ok = ""
            except Exception as e:
                ok = f"   !! {type(e).__name__}: {e}"
            print(f"{n}\t{b}\t{d}{ok}")
        print(len(V), "variants")

# Round 2 (after the 2019-22 screen): the picks are rerun on 2023-26, plus four combinations of the least-losing pieces (all 8 years)
PICKS = ["lock_ordered", "bias_draw", "bias_flip", "post_bias_draw", "post_bias_flip", "post_conf_3tf", "post_conf_4tf", "WP", "WT"]
COMBOS = {
    "c_ordered_flip": ("lock_ordered", dict(W, draw_lock_pick="ordered", htf_bias="flip")),
    "c_ordered_draw": ("lock_ordered", dict(W, draw_lock_pick="ordered", htf_bias="draw")),
    "c_post_flip_conf3": ("post_bias_flip", dict(BASES["WP"], htf_bias="flip", conf_min_n=3)),
    "c_post_draw_conf3": ("post_bias_draw", dict(BASES["WP"], htf_bias="draw", conf_min_n=3)),
}
