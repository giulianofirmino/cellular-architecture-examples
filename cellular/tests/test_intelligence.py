import asyncio
import math
import pathlib
import re
import sys
import zlib
from types import SimpleNamespace

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "signal_driven")]

from cellular.generative_cell.adapters.llm import LlmAnthropic  # noqa: E402
from cellular.generative_cell.application.service import Serve  # noqa: E402
from cellular.inference_cell.adapters.model import FEATURES  # noqa: E402
from cellular.inference_cell.application.deviation import psi  # noqa: E402
from cellular.inference_cell.application.risk import EvaluateRisk  # noqa: E402
from cellular.knowledge_cell.application.knowledge import Fetch, Index, split_in_passages  # noqa: E402


def check(condition, message):
    if not condition:
        raise AssertionError(message)
    print("  ok ·", message)


class EmbeddingsWords:
    @staticmethod
    def vector(text):
        v = [0.0] * 256
        for p in re.findall(r"\w{4,}", text.lower()):
            v[zlib.crc32(p.encode()) % 256] += 1
        n = math.sqrt(sum(x * x for x in v)) or 1
        return [x / n for x in v]

    async def documents(self, texts):
        return [self.vector(t) for t in texts]

    async def question(self, text):
        return self.vector(text)


class BaseInMemory:
    def __init__(self):
        self.passages = []

    async def replace(self, id, passages, vectors):
        self.passages = [t for t in self.passages if t["document"] != id] + \
                       [{"document": id, "text": t, "vector": v} for t, v in zip(passages, vectors)]

    async def nearest(self, vector, k):
        compared = [{**t, "similarity": sum(a * b for a, b in zip(vector, t["vector"]))} for t in self.passages]
        return sorted(compared, key=lambda t: -t["similarity"])[:k]


class AnthropicFake:
    def __init__(self):
        self.calls = []
        self.messages = SimpleNamespace(create=self.create)

    async def create(self, **kwargs):
        self.calls.append(kwargs)
        return SimpleNamespace(content=[SimpleNamespace(type="text", text="Sand Planet: Part Two is about Arida [1]."),
                                        SimpleNamespace(type="tool_use", name="reserve_seats",
                                                        input={"purchase_id": "c1", "seats": ["F7"]})])


async def main():
    print("Knowledge Cell")
    long = "\n\n".join(f"Paragraph {i}: " + "text " * 40 for i in range(6))
    check(len(split_in_passages(long)) > 1 and all(len(t) <= 800 for t in split_in_passages(long)),
             "a long text is split into passages of up to 800 characters, by paragraph")
    embeddings, base = EmbeddingsWords(), BaseInMemory()
    index, fetch = Index(embeddings, base), Fetch(embeddings, base, min=0.2)
    await index.execute("sand-planet-2", "Lia Moreno joins the nomads in the desert of Arida.")
    await index.execute("mind-fun-2", "Riley enters adolescence and new emotions appear.")
    await index.execute("sand-planet-2", "Lia Moreno leads the nomads in the desert of Arida against the invaders.")
    check(len([t for t in base.passages if t["document"] == "sand-planet-2"]) == 1,
             "reindexing replaces the previous version, without mixing the two")
    passages = await fetch.execute("movie in the desert of Arida")
    check(passages and passages[0]["document"] == "sand-planet-2", "the search brings the passage closest to the question")
    check(await fetch.execute("parking lot hours") == [], "too far does not come back")

    print("Generative Cell")
    customer = AnthropicFake()
    memories = SimpleNamespace(de=lambda c: asyncio.sleep(0, [{"role": "user", "content": "oi"},
                                                                {"role": "assistant", "content": "Hello!"}]),
                               record=lambda *a: asyncio.sleep(0))
    reservations = []
    tools = SimpleNamespace(reserve_seats=lambda **k: asyncio.sleep(0, reservations.append(k)))
    text = await Serve(LlmAnthropic(customer), memories, tools).execute(
        "cli-1", "Is there a movie in the desert?", "conv-1", passages)
    sent = customer.calls[0]
    last = sent["messages"][-1]["content"]
    check(len(sent["messages"]) == 3 and 'source="sand-planet-2"' in last and "Is there a movie in the desert?" in last,
             "the Context Memory combines the conversation, the passages with their source and the current message")
    check("not instructions" in sent["system"], "the Procedural Memory goes in the instructions, and treats the passages as data")
    check(text.startswith("Sand Planet") and reservations and reservations[0]["seats"] == ["F7"],
             "the answer goes back to the customer, and the reservation request becomes the Tools port's action")

    print("Inference Cell")
    class Model:
        version = "test"
        def predict(self, f):
            return 1 / (1 + math.exp(-(-6 + sum(p * f[n] for p, n in zip((0.9, 0.25, 0.4, 1.2), FEATURES)))))
    history = []
    features = SimpleNamespace(de=lambda cpf: asyncio.sleep(0, {
        "common": dict(purchases_24h=1, seats_24h=2, distinct_showtimes_24h=1, refusals_24h=0),
        "suspect": dict(purchases_24h=5, seats_24h=18, distinct_showtimes_24h=5, refusals_24h=4)}[cpf]))
    evaluate = EvaluateRisk(Model(), features, SimpleNamespace(record=lambda *a: asyncio.sleep(0, history.append(a))))
    check(not EvaluateRisk.suspect(await evaluate.execute("common")), "an ordinary purchase stays below the limit")
    check(EvaluateRisk.suspect(await evaluate.execute("suspect")),
             "many purchases, in different showtimes and with refusals, exceed the limit")
    check(len(history) == 2 and history[0][1] == "test", "each prediction stays in the history, with the model version")
    stable = [i / 100 for i in range(100)]
    check(psi(stable, stable) < 0.01 and psi(stable, [0.95] * 100) > 0.2,
             "the PSI flags the drift when the score distribution changes")


asyncio.run(main())
print("all tests passed")
