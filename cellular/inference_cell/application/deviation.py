from __future__ import annotations

import bisect
import math

DEVIATION = 0.2


# [book:ic_psi]
def psi(reference: list[float], current: list[float], ranges: int = 10) -> float:
    limits = [i / ranges for i in range(1, ranges)]
    def proportions(amounts):
        count = [0] * ranges
        for v in amounts:
            count[bisect.bisect_right(limits, v)] += 1
        return [max(c / len(amounts), 1e-4) for c in count]
    r, a = proportions(reference), proportions(current)
    return sum((x - y) * math.log(x / y) for x, y in zip(a, r))
# [/book:ic_psi]
