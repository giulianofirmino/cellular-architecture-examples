from __future__ import annotations

from signal_driven.agents.tools import Tools
from signals import Cell, Signal, SignalClient

from ..application.serve import Policies

# [book:sd_qa_service]
RECOMMENDATION_QUESTION = Signal(
    "MovieRecommendationQuestion",
    "Asks a movie specialist what to recommend, in natural language, with the context alongside.",
    schemas={"V1": {"type": "object", "required": ["question"],
                    "properties": {"question": {"type": "string"}, "context": {"type": "object"}}}})

SERVICE = (Cell.named("customer-service")
                   .in_group("Service")
                   .emits(RECOMMENDATION_QUESTION)
                   .interested_in("MovieRecommendationAnswer"))

def tools(signals: SignalClient) -> Tools:
    return Tools(signals, questions=[RECOMMENDATION_QUESTION])
# [/book:sd_qa_service]


# [book:sd_service_actions]
async def connect() -> SignalClient:
    return await SignalClient.connect(
        SERVICE
            .interested_in("*", context_group="Sales", kind="command")
            .interested_in("*", context_group="Sales", kind="alert"))

def receive(signals: SignalClient, policies: Policies) -> None:
    # [sem:sd_service_actions]
    # [book:sd_service_alert]
    signals.on("FraudDetected", lambda signal: policies.restrict(signal.get("cpf")))
    # [/book:sd_service_alert]
    # [/sem]
    signals.on("*", lambda alert: policies.adjust(alert.type, alert.data), kind="alert")
    signals.start()
# [/book:sd_service_actions]
