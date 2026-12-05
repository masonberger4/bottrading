"""Trading engine for the 2026 lecture model (docs/model_2026/MODEL.md v1.0, layers L00-L14 and L16).

Backtest only: it never places orders. Every layer is a named gate that can be enforced or only logged,
so losing trades can be compared layer by layer. Every number the lectures leave to the eye is a field of
`Config`, written down as "our interpretation" in docs/model_2026/ENGINE.md before any scored run.
"""
__version__ = "0.1.0"
