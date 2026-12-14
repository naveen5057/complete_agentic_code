from decimal import Decimal, InvalidOperation
import re


def decimal_value(value):
    s = str(value).strip().replace(",", "")
    if s.startswith("(") and s.endswith(")"):
        s = "-" + s[1:-1]
    if not re.fullmatch(r"[+-]?\d+(?:\.\d+)?", s):
        raise ValueError("Ambiguous numeric value")
    return Decimal(s)


def reconcile(assets, liabilities, equity, tolerance="0.01"):
    a, l, e, t = map(decimal_value, (assets, liabilities, equity, tolerance))
    if t < 0:
        raise ValueError("Negative tolerance")
    delta = a - l - e
    return {
        "difference": str(delta),
        "passed": abs(delta) <= t,
        "note": "Inputs must share currency, unit, period and reporting scope.",
    }
