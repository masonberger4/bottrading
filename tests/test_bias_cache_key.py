"""study._bias_cache: a dict-valued table keyword (tf_lookback) must not break the cache key (switch screen 2026-11-30)."""
from mentorship import study


def test_freeze_makes_dict_keywords_hashable():
    kw = {"bx": "x", "tf_lookback": {"D": 252, "4h": 63}, "lst": [1, 2], "st": {3, 1}}
    key = tuple(sorted((k, study._freeze(v)) for k, v in kw.items()))
    hash(key)
    assert dict(key)["tf_lookback"] == (("4h", 63), ("D", 252))
    assert dict(key)["st"] == (1, 3)


def test_freeze_is_order_independent_and_leaves_scalars():
    assert study._freeze({"a": 1, "b": 2}) == study._freeze({"b": 2, "a": 1})
    assert study._freeze("raw") == "raw" and study._freeze(5) == 5
