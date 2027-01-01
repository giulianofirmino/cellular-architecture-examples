from signals import Cell, SignalClient


async def connect() -> SignalClient:
    return await SignalClient.connect(Cell.named("fraud-detection").in_group("Sales").emits("FraudDetected"))
