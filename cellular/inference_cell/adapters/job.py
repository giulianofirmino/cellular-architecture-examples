from __future__ import annotations

from datetime import date, timedelta

from ..application.deviation import DEVIATION, psi


# [book:ic_job]
async def verify_deviation(predictions, version: str, reference: list[float], metrics) -> float:
    today = date.today()
    yesterday = await predictions.scores(version, (today - timedelta(days=1)).isoformat(), today.isoformat())
    index = psi(reference, yesterday)
    metrics.record("frauds_psi", index, version=version)
    if index > DEVIATION:
        metrics.alert("fraud model drifted", version=version, psi=round(index, 3))
    return index
# [/book:ic_job]
