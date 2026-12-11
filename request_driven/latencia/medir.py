"""Mede o tamanho e o tempo de serialização da mesma resposta em JSON e em Protobuf.

    python -m request_driven.latencia.medir

A mensagem é a ListarSessoesReply do .proto, montada em tempo de execução para não depender do protoc.
"""
from __future__ import annotations

import json
import timeit

from google.protobuf import descriptor_pb2, descriptor_pool, message_factory


# [livro:rd_medir]
def _tipos():
    arquivo = descriptor_pb2.FileDescriptorProto(name="medir.proto", package="medir")
    sessao = arquivo.message_type.add(name="Sessao")
    for n, (campo, tipo) in enumerate((("id", 9), ("filme_id", 9), ("sala", 9), ("inicio", 9), ("preco", 3)), 1):
        sessao.field.add(name=campo, number=n, type=tipo, label=1)          # 9 = string, 3 = int64
    resposta = arquivo.message_type.add(name="ListarSessoesReply")
    resposta.field.add(name="sessoes", number=1, type=11, label=3, type_name=".medir.Sessao")
    pool = descriptor_pool.DescriptorPool(); pool.Add(arquivo)
    return message_factory.GetMessageClass(pool.FindMessageTypeByName("medir.ListarSessoesReply"))


def medir(quantidade: int = 20, repeticoes: int = 20_000) -> dict:
    sessoes = [{"id": f"sessao-{i:05d}", "filme_id": "planeta-areia-2", "sala": f"sala-{i % 8 + 1}",
                "inicio": f"2026-06-20T{14 + i % 8}:30:00-03:00", "preco": 3200 + i * 50} for i in range(quantidade)]
    Resposta = _tipos()
    proto = Resposta(sessoes=sessoes)
    corpo_json = json.dumps({"sessoes": sessoes}).encode()
    corpo_proto = proto.SerializeToString()
    t = lambda f: timeit.timeit(f, number=repeticoes) / repeticoes * 1e6            # microssegundos
    return {
        "bytes": {"json": len(corpo_json), "protobuf": len(corpo_proto)},
        "serializar_us": {"json": t(lambda: json.dumps({"sessoes": sessoes}).encode()),
                          "protobuf": t(proto.SerializeToString)},
        "ler_us": {"json": t(lambda: json.loads(corpo_json)),
                   "protobuf": t(lambda: Resposta.FromString(corpo_proto))},
    }
# [/livro:rd_medir]


if __name__ == "__main__":
    print(json.dumps(medir(), indent=1))
