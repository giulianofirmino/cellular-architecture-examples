from __future__ import annotations

from signals import Cell, SignalClient

from ..application.recommend import Recommend


# [book:sd_qa_recommendation]
async def connect() -> SignalClient:
    return await SignalClient.connect(
        Cell.named("movie-recommendation")
            .in_group("Service")
            .emits("MovieRecommendationAnswer")
            .interested_in("MovieRecommendationQuestion")
            .interested_in("*", context_group="Schedule", kind="command"))

def receive(signals: SignalClient, recommend: Recommend) -> None:
    signals.on("MovieRecommendationQuestion", recommend.execute)
    signals.start()
# [/book:sd_qa_recommendation]
