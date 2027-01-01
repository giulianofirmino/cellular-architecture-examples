from __future__ import annotations

import json
import timeit

from google.protobuf import descriptor_pb2, descriptor_pool, message_factory


# [book:rd_measure]
def _types():
    file = descriptor_pb2.FileDescriptorProto(name="measure.proto", package="measure")
    showtime = file.message_type.add(name="Showtime")
    for n, (field, type) in enumerate((("id", 9), ("movie_id", 9), ("screen", 9), ("start", 9), ("price", 3)), 1):
        showtime.field.add(name=field, number=n, type=type, label=1)
    response = file.message_type.add(name="ListShowtimesReply")
    response.field.add(name="showtimes", number=1, type=11, label=3, type_name=".measure.Showtime")
    pool = descriptor_pool.DescriptorPool(); pool.Add(file)
    return message_factory.GetMessageClass(pool.FindMessageTypeByName("measure.ListShowtimesReply"))


def measure(quantity: int = 20, repetitions: int = 20_000) -> dict:
    showtimes = [{"id": f"showtime-{i:05d}", "movie_id": "sand-planet-2", "screen": f"screen-{i % 8 + 1}",
                "start": f"2026-06-20T{14 + i % 8}:30:00-03:00", "price": 3200 + i * 50} for i in range(quantity)]
    Response = _types()
    proto = Response(showtimes=showtimes)
    json_body = json.dumps({"showtimes": showtimes}).encode()
    body_proto = proto.SerializeToString()
    t = lambda f: timeit.timeit(f, number=repetitions) / repetitions * 1e6
    return {
        "bytes": {"json": len(json_body), "protobuf": len(body_proto)},
        "serialize_us": {"json": t(lambda: json.dumps({"showtimes": showtimes}).encode()),
                          "protobuf": t(proto.SerializeToString)},
        "read_us": {"json": t(lambda: json.loads(json_body)),
                   "protobuf": t(lambda: Response.FromString(body_proto))},
    }
# [/book:rd_measure]


if __name__ == "__main__":
    print(json.dumps(measure(), indent=1))
