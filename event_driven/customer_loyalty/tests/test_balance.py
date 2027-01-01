import asyncio
import pathlib
import sys

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parents[3])]

from event_driven.customer_loyalty.application import current_balance  # noqa: E402
from event_driven.customer_loyalty.application.current_balance import CurrentBalance  # noqa: E402


class Events:
    def __init__(self, events):
        self.events, self.snapshots, self.read = events, [], 0

    async def last_snapshot(self, customer_id):
        return self.snapshots[-1] if self.snapshots else None

    async def since(self, customer_id, review):
        new = [(t, d, i) for i, (t, d) in enumerate(self.events) if i > review]
        self.read += len(new)
        return new

    async def write_snapshot(self, customer_id, balance, review):
        self.snapshots.append((balance, review))


class Balances:
    def __init__(self):
        self.amounts = {}

    async def write(self, customer_id, balance):
        self.amounts[customer_id] = balance


def check(condition, message):
    if not condition:
        raise AssertionError(message)
    print("  ok ·", message)


async def main():
    events = Events([("PointsAccrued", {"points": 120}), ("PointsAccrued", {"points": 80}),
                       ("PointsRedeemed", {"points": 150})])
    balances = Balances()
    case = CurrentBalance(events, balances)
    check(await case.execute("42") == 50, "the balance is the sum: +120 +80 −150 = 50")
    check(balances.amounts["42"] == 50, "the balance stays in Loyalty's database")

    current_balance.INTERVAL_SNAPSHOT = 2
    events = Events([("PointsAccrued", {"points": 10})] * 5)
    case = CurrentBalance(events, Balances())
    await case.execute("7")
    events.events += [("PointsRedeemed", {"points": 20})]
    events.read = 0
    check(await case.execute("7") == 30 and events.read == 1,
             "the second run starts from the snapshot and reads only the new event")


if __name__ == "__main__":
    print("Event Reduction in Customer Loyalty")
    asyncio.run(main())
