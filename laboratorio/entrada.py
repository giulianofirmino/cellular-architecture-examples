"""Entrada do contêiner do laboratório: prepara, verifica e sobe a arquitetura escolhida.

1. espera a infraestrutura da arquitetura responder (PostgreSQL, Kafka, NATS...);
2. gera os stubs gRPC a partir dos .proto (em .gerado/, que está no PYTHONPATH);
3. confere os exemplos da arquitetura (python verificar.py <arquitetura>) e roda os testes dela;
4. sobe a aplicação da arquitetura em :8000, quando ela já roda no laboratório; senão, sobe em :8000
   uma página que diz o que está disponível e como testar, e o contêiner fica no ar para o `cinema shell`.

A arquitetura vem da variável ARQUITETURA. O resultado de cada passo aparece em `cinema logs`.
"""
from __future__ import annotations

import json
import os
import pathlib
import socket
import subprocess
import sys
import time

RAIZ = pathlib.Path(__file__).resolve().parents[1]
ARQUITETURAS = json.loads((RAIZ / "laboratorio" / "arquiteturas.json").read_text(encoding="utf-8"))
PORTAS = {"postgres": 5432, "mongo": 27017, "redis": 6379, "kafka": 9092, "schema-registry": 8081,
          "eventstoredb": 2113, "rabbitmq": 5672, "nats": 4222, "mosquitto": 1883}
GERADO = RAIZ / ".gerado"


def titulo(texto: str):
    print(f"\n== {texto}", flush=True)


def esperar(servicos: list[str], limite: float = 180):
    for servico in servicos:
        porta, inicio = PORTAS[servico], time.time()
        while True:
            try:
                socket.create_connection((servico, porta), timeout=2).close()
                print(f"  ok · {servico}:{porta}", flush=True)
                break
            except OSError:
                if time.time() - inicio > limite:
                    print(f"  !! {servico}:{porta} não respondeu em {limite:.0f}s", flush=True)
                    break
                time.sleep(2)


def gerar_grpc():
    GERADO.mkdir(exist_ok=True)
    for proto in sorted(RAIZ.glob("*/proto/*.proto")):
        r = subprocess.run([sys.executable, "-m", "grpc_tools.protoc", f"-I{proto.parent}",
                            f"--python_out={GERADO}", f"--grpc_python_out={GERADO}", proto.name],
                           capture_output=True, text=True)
        print(f"  {'ok' if r.returncode == 0 else '!!'} · {proto.relative_to(RAIZ)}"
              + ("" if r.returncode == 0 else f": {r.stderr.strip()}"), flush=True)


def rodar(comando: list[str]) -> bool:
    print("  $", " ".join(comando), flush=True)
    return subprocess.run(comando, cwd=RAIZ).returncode == 0


def main():
    nome = os.environ.get("ARQUITETURA", "monolithic")
    arq = ARQUITETURAS[nome]
    print(f"Laboratório do Nosso Cinema · {arq['nome']}\n{arq['descricao']}", flush=True)
    if arq.get("notas"):
        print("Nota:", arq["notas"], flush=True)

    if arq["infra"]:
        titulo("Infraestrutura")
        esperar(arq["infra"])
    titulo("Stubs gRPC")
    gerar_grpc()

    titulo("Verificação dos exemplos")
    resultados = {"verificar.py": rodar([sys.executable, "verificar.py", nome])}
    titulo("Testes")
    for teste in arq["testes"]:
        resultados[teste] = rodar([sys.executable, teste])
    titulo("Resumo")
    for nome_teste, passou in resultados.items():
        print(f"  {'ok' if passou else 'FALHOU'} · {nome_teste}", flush=True)

    titulo("Aplicação")
    modulo = arq.get("aplicacao") or "laboratorio.apps.sem_aplicacao"
    os.execvp(sys.executable, [sys.executable, "-m", "laboratorio.servidor", modulo, "--porta", "8000"])


if __name__ == "__main__":
    main()
