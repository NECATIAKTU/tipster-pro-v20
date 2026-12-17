"""Shared V20 selection contract; no model fitting or archive writes."""
from math import isfinite
from collections.abc import Mapping

LINES = tuple(f'{i}.5' for i in range(1, 7))


def choose(probabilities, *, unit=False):
    """Select highest eligible OVER, never use 1.5 as fallback.

    Units must be explicitly specified; do not round before thresholding.
    Invalid vectors are rejected, not silently interpreted as low confidence.
    """
    if not isinstance(probabilities, Mapping) or set(probabilities) != set(LINES):
        raise ValueError('six exact goal lines required')
    values = [probabilities[k] for k in LINES]
    upper, threshold = (1, .65) if unit else (100, 65)
    if any(type(x) not in (int, float) or not 0 <= x <= upper or not isfinite(x) for x in values):
        raise ValueError('invalid probabilities')
    if any(a < b for a, b in zip(values, values[1:])):
        raise ValueError('nonmonotone probabilities')
    return next((k+' UST' for k in reversed(LINES[1:]) if probabilities[k] >= threshold), 'RISKLI')
