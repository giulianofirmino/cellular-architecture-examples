import asyncio
import pathlib
import sys
from collections import Counter

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT)]

from microservice.ticket_purchase.adapters.output.choices import ChoicesInRedis  # noqa: E402
from microservice.scale.balancer import HashRing, ByLoad, ByAvailability, ByWeight  # noqa: E402
from microservice.scale.limits import TokenBucket  # noqa: E402
from microservice.scale.regions import ByRegion  # noqa: E402


def check(condition, message):
    if not condition:
        raise AssertionError(message)
    print("  ok ·", message)


class RedisInMemory:
    def __init__(self):
        self.amounts, self.hashes = {}, {}

    async def set(self, key, amount, ex=None):
        self.amounts[key] = amount

    async def get(self, key):
        return self.amounts.get(key)

    async def hmget(self, key, *fields):
        h = self.hashes.get(key, {})
        return [h.get(c) for c in fields]

    async def hset(self, key, mapping):
        self.hashes.setdefault(key, {}).update(mapping)


class Health:
    def __init__(self, no_ar):
        self.no_ar_ = set(no_ar)

    def ready(self, instance):
        return instance in self.no_ar_

    def no_ar(self, region):
        return region in self.no_ar_


async def horizontal_scaling():
    redis = RedisInMemory()
    await ChoicesInRedis(redis).store("91", ["F7", "F8"])
    check(await ChoicesInRedis(redis).fetch("91") == ["F7", "F8"],
             "Horizontal Scaling: another instance finds the choice in Redis")


def load_balancing():
    d = ByAvailability(["a", "b", "c"], Health({"a"}))
    check(d.available() == ["a"], "Availability-Based: only the instance that is up and ready enters the choice")
    d = ByAvailability(["a", "b"], Health({"r"}), reservations=["r"])
    check(d.available() == ["r"], "Availability-Based: the backup only enters when the main ones go down")

    load = ByLoad(ByAvailability(["a", "b"], Health({"a", "b"})))
    load.in_progress["a"] = 1
    check([load.choose() for _ in range(5)] == ["b"] * 5,
             "Load-Based: with A busy, queries go to B")

    weight = ByWeight({"v1-a": 3, "v1-b": 3, "v1-c": 3, "v2-d": 1})
    account = Counter(weight.choose() for _ in range(100))
    check(account["v2-d"] == 10, "Weighted Round Robin: the canary receives 10% of the requests")
    weight.adjust("v2-d", 0)
    check("v2-d" not in {weight.choose() for _ in range(90)}, "Weighted Round Robin: weight 0 removes the canary")

    two, three = HashRing(["A", "B"]), HashRing(["A", "B", "C"])
    customers = [f"customer-{i}" for i in range(1000)]
    check(all(two.choose(c) == two.choose(c) for c in customers),
             "Consistent Hashing: the same customer always goes to the same instance")
    moved = sum(two.choose(c) != three.choose(c) for c in customers) / len(customers)
    check(moved < 0.45, f"Consistent Hashing: when C joins, only {moved:.0%} of the customers change owner")

    regions = ByRegion(lambda ip: "northeast", Health({"south", "southeast"}))
    check(regions.choose("200.1.2.3") == "southeast", "Geolocation Routing: with the northeast down, Recife goes to the southeast")


async def rate_limiting():
    limit = TokenBucket(RedisInMemory(), rate=5, max=10)
    responses = [(await limit.allow("customer-42"))[0] for _ in range(12)]
    check(responses.count(True) == 10, "Rate Limiting: the burst passes up to 10 and the rest is rejected")


if __name__ == "__main__":
    print("Scalability in Microservice Architecture")
    asyncio.run(horizontal_scaling())
    load_balancing()
    asyncio.run(rate_limiting())
