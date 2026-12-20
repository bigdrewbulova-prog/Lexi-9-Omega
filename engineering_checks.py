"""Deterministic, task-agnostic dimensional checks; no task or grader access."""
from decimal import Decimal, InvalidOperation, localcontext

# Unit scale to SI, and physical dimension. No implicit dimension conversions.
UNITS = {"mm": ("length", "0.001"), "cm": ("length", "0.01"), "m": ("length", "1"),
         "km": ("length", "1000"), "in": ("length", "0.0254"), "ft": ("length", "0.3048"),
         "N": ("force", "1"), "kN": ("force", "1000"), "Pa": ("pressure", "1"),
         "kPa": ("pressure", "1000"), "MPa": ("pressure", "1000000"), "GPa": ("pressure", "1000000000"),
         "kg": ("mass", "1"), "g": ("mass", "0.001")}
for length in ["mm", "cm", "m", "km", "in", "ft"]:
    for power, dimension in [(2, "area"), (3, "volume")]:
        UNITS[length + str(power)] = (dimension, str(Decimal(UNITS[length][1]) ** power))


def convert(value: str, source: str, target: str) -> str:
    if not isinstance(value, str) or len(value) > 100:
        raise ValueError("value must be a bounded decimal string")
    source = source.replace("²", "2").replace("³", "3").replace("^", "")
    target = target.replace("²", "2").replace("³", "3").replace("^", "")
    if source not in UNITS or target not in UNITS:
        raise ValueError("unsupported unit")
    sdim, scale = UNITS[source]
    tdim, divisor = UNITS[target]
    if sdim != tdim:
        raise ValueError("incompatible physical dimensions")
    try:
        with localcontext() as ctx:
            ctx.prec = 34
            number = Decimal(value)
            if not number.is_finite() or (number and abs(number.adjusted()) > 100):
                raise ValueError("non-finite or out-of-range number")
            return format(number * Decimal(scale) / Decimal(divisor), "f")
    except InvalidOperation as exc:
        raise ValueError("invalid decimal") from exc
