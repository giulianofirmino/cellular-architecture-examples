#!/usr/bin/env python3
"""cinema: a CLI do laboratório do Nosso Cinema. Monta e sobe cada arquitetura do livro com Docker Compose.

    python cinema.py                         menu interativo: escolha a arquitetura e o que fazer
    python cinema.py listar                  as arquiteturas, o que cada uma sobe e as portas
    python cinema.py subir event_driven      infraestrutura + laboratório + portal de docs
    python cinema.py status                  o que está no ar
    python cinema.py logs event_driven       acompanha o laboratório (verificação, testes, aplicação)
    python cinema.py testar event_driven     roda de novo a verificação e os testes da arquitetura
    python cinema.py shell event_driven      um terminal dentro do laboratório
    python cinema.py descer event_driven     para tudo (--limpar apaga também os dados)
    python cinema.py docs                    regera a documentação das APIs (docs/api)
    python cinema.py portal                  sobe só o portal de docs em http://localhost:8080
    python cinema.py doutor                  confere se o Docker e o Compose estão prontos

Só usa a biblioteca padrão do Python (3.9+). Precisa do Docker com o Compose v2.20 ou mais novo.
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import shutil
import subprocess
import sys

RAIZ = pathlib.Path(__file__).resolve().parent
ARQUITETURAS = json.loads((RAIZ / "laboratorio" / "arquiteturas.json").read_text(encoding="utf-8"))
PORTAS = {"postgres": "localhost:5432 (cinema/cinema)", "mongo": "localhost:27017", "redis": "localhost:6379",
          "kafka": "localhost:19092", "schema-registry": "http://localhost:8081",
          "eventstoredb": "http://localhost:2113", "rabbitmq": "localhost:5672 · painel http://localhost:15672 (guest/guest)",
          "nats": "localhost:4222 · monitoramento http://localhost:8222", "mosquitto": "localhost:1883"}
BROKERS = ("nats", "kafka", "rabbit-stream")
COR = sys.stdout.isatty() and os.environ.get("NO_COLOR") is None


def cor(texto: str, codigo: str) -> str:
    return f"\033[{codigo}m{texto}\033[0m" if COR else texto


def ok(t): print(cor("✔ ", "32") + t)
def aviso(t): print(cor("! ", "33") + t)
def erro(t): print(cor("✘ ", "31") + t, file=sys.stderr)


def compose_base() -> list[str]:
    if shutil.which("docker") and subprocess.run(["docker", "compose", "version"], capture_output=True).returncode == 0:
        return ["docker", "compose"]
    if shutil.which("docker-compose"):
        return ["docker-compose"]
    erro("Não encontrei o Docker Compose. Instale o Docker Desktop (ou o Docker Engine com o plugin compose).")
    sys.exit(1)


def projeto(arq: str) -> str:
    return f"cinema-{arq.replace('_', '-')}"


def compose(arq: str | None, *args: str, broker: str | None = None, checar: bool = True,
            capturar: bool = False) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    comando = compose_base() + ["-f", str(RAIZ / "compose.yaml")]
    if arq:
        env["ARQUITETURA"] = arq
        comando += ["-p", projeto(arq)]
        perfil = ARQUITETURAS[arq]["perfil"]
        if perfil:
            comando += ["--profile", perfil]
    if broker:
        env["SIGNAL_INBOX"] = broker
    comando += list(args)
    print(cor("$ " + " ".join(comando), "2"))
    r = subprocess.run(comando, cwd=RAIZ, env=env, capture_output=capturar, text=True)
    if checar and r.returncode != 0:
        erro("O comando acima falhou.")
        sys.exit(r.returncode)
    return r


def escolher_arquitetura(valor: str | None) -> str:
    if valor in ARQUITETURAS:
        return valor
    if valor:
        parecidas = [a for a in ARQUITETURAS if valor.replace("-", "_") in a]
        if len(parecidas) == 1:
            return parecidas[0]
        erro(f"Arquitetura desconhecida: {valor}. Use uma destas: {', '.join(ARQUITETURAS)}")
        sys.exit(2)
    return menu_arquitetura()


def menu_arquitetura() -> str:
    print(cor("\nArquiteturas do Nosso Cinema", "1"))
    nomes = list(ARQUITETURAS)
    for i, a in enumerate(nomes, 1):
        info = ARQUITETURAS[a]
        infra = ", ".join(info["infra"]) or "em memória"
        print(f"  {i:2}. {info['nome']:<22} {cor(infra, '2')}")
    while True:
        r = input("\nNúmero da arquitetura (ou q para sair): ").strip().lower()
        if r in ("q", "sair", ""):
            sys.exit(0)
        if r.isdigit() and 1 <= int(r) <= len(nomes):
            return nomes[int(r) - 1]
        if r in ARQUITETURAS:
            return r


def projetos_no_ar() -> list[str]:
    r = subprocess.run(compose_base() + ["ls", "--format", "json"], capture_output=True, text=True)
    try:
        return [p["Name"] for p in json.loads(r.stdout or "[]") if p["Name"].startswith("cinema-")
                and "running" in p.get("Status", "")]
    except json.JSONDecodeError:
        return []


# ---------------------------------------------------------------- comandos

def cmd_listar(_):
    for a, info in ARQUITETURAS.items():
        print(cor(f"\n{info['nome']}", "1") + cor(f"  ({a})", "2"))
        print(f"  {info['descricao']}")
        print(f"  Infraestrutura: {', '.join(info['infra']) or 'nenhuma (roda em memória)'}")
        print(f"  Aplicação no laboratório: {'sim, em http://localhost:8000' if info.get('aplicacao') else 'ainda não; a página :8000 diz o que testar'}")
        print(f"  Testes: {', '.join(info['testes'])}")
        if info.get("notas"):
            print(f"  Nota: {info['notas']}")
        print(cor(f"  python cinema.py subir {a}", "36"))


def cmd_subir(a):
    arq = escolher_arquitetura(a.arquitetura)
    info = ARQUITETURAS[arq]
    broker = a.broker or ("nats" if arq in ("signal_driven", "cellular") else None)
    outros = [p for p in projetos_no_ar() if p != projeto(arq)]
    for p in outros:
        aviso(f"Parando {p} para liberar as portas (8000, 8080 e as da infraestrutura).")
        subprocess.run(compose_base() + ["-p", p, "down"], cwd=RAIZ)
    servicos = [] if not a.sem_portal else ["laboratorio"] + info["infra"]
    compose(arq, "up", "-d", *([] if a.sem_build else ["--build"]), "--remove-orphans", *servicos, broker=broker)
    print()
    ok(f"{info['nome']} no ar (projeto {projeto(arq)}).")
    if info.get("aplicacao"):
        print(f"  Aplicação:   http://localhost:8000   (rotas em /_rotas)")
    else:
        print(f"  Laboratório: http://localhost:8000   (o que está disponível e como testar)")
    if not a.sem_portal:
        print(f"  Docs:        http://localhost:8080/#{arq}")
    for s in info["infra"]:
        print(f"  {s:<12} {PORTAS[s]}")
    if broker and arq in ("signal_driven", "cellular"):
        print(f"  Signal Stream: SIGNAL_INBOX={broker} (troque com --broker {'|'.join(BROKERS)})")
    if info.get("notas"):
        aviso(info["notas"])
    print(f"\n  O laboratório verifica os exemplos e roda os testes ao subir: python cinema.py logs {arq}")


def cmd_descer(a):
    if a.todas:
        alvos = projetos_no_ar()
    elif a.arquitetura:
        alvos = [projeto(escolher_arquitetura(a.arquitetura))]
    else:
        alvos = projetos_no_ar()
    if not alvos:
        aviso("Nada do laboratório está no ar.")
        return
    for p in alvos:
        subprocess.run(compose_base() + ["-p", p, "down", "--remove-orphans"] + (["-v"] if a.limpar else []), cwd=RAIZ)
        ok(f"{p} parado{' e com os dados apagados' if a.limpar else ''}.")


def cmd_status(_):
    no_ar = projetos_no_ar()
    if not no_ar:
        aviso("Nada do laboratório está no ar. Suba uma arquitetura: python cinema.py subir <arquitetura>")
        return
    for p in no_ar:
        print(cor(f"\n{p}", "1"))
        subprocess.run(compose_base() + ["-p", p, "ps", "--format", "table {{.Service}}\t{{.State}}\t{{.Ports}}"], cwd=RAIZ)


def cmd_logs(a):
    arq = escolher_arquitetura(a.arquitetura)
    compose(arq, "logs", "-f", "--tail", "200", a.servico or "laboratorio", checar=False)


def no_ar(arq: str) -> bool:
    return projeto(arq) in projetos_no_ar()


def cmd_testar(a):
    arq = escolher_arquitetura(a.arquitetura)
    info = ARQUITETURAS[arq]
    passos = [["python", "verificar.py", arq]] + [["python", t] for t in info["testes"]]
    falhas = 0
    for passo in passos:
        if no_ar(arq):
            r = compose(arq, "exec", "-T", "laboratorio", *passo, checar=False)
        else:
            r = compose(arq, "run", "--rm", "--no-deps", "laboratorio", *passo, checar=False)
        falhas += r.returncode != 0
    (ok if not falhas else erro)(f"{len(passos) - falhas} de {len(passos)} passaram.")
    sys.exit(1 if falhas else 0)


def cmd_shell(a):
    arq = escolher_arquitetura(a.arquitetura)
    if not no_ar(arq):
        aviso(f"{arq} não está no ar; subindo o laboratório antes.")
        compose(arq, "up", "-d", "laboratorio")
    compose(arq, "exec", "laboratorio", "bash", checar=False)


def cmd_docs(a):
    r = subprocess.run([sys.executable, str(RAIZ / "laboratorio" / "gerar_docs.py")], cwd=RAIZ)
    if r.returncode != 0:
        aviso("Não consegui gerar com o Python daqui; gerando dentro do laboratório.")
        compose("monolithic", "run", "--rm", "--no-deps", "laboratorio", "python", "laboratorio/gerar_docs.py")
    ok("Documentação regerada em docs/api. Com o portal no ar, é só recarregar http://localhost:8080")


def cmd_portal(_):
    subprocess.run(compose_base() + ["-f", str(RAIZ / "compose.yaml"), "-p", "cinema-docs", "up", "-d", "--build", "docs"],
                   cwd=RAIZ, check=True)
    ok("Portal de docs em http://localhost:8080")


def cmd_doutor(_):
    tudo = True
    if not shutil.which("docker"):
        erro("Docker não encontrado: https://docs.docker.com/get-docker/")
        sys.exit(1)
    r = subprocess.run(["docker", "info", "--format", "{{.ServerVersion}}"], capture_output=True, text=True)
    if r.returncode == 0:
        ok(f"Docker {r.stdout.strip()} no ar")
    else:
        erro("O Docker está instalado, mas não está rodando (abra o Docker Desktop).")
        tudo = False
    r = subprocess.run(["docker", "compose", "version", "--short"], capture_output=True, text=True)
    versao = r.stdout.strip().lstrip("v")
    if r.returncode == 0:
        partes = [int(x) for x in versao.split("-")[0].split(".")[:2] if x.isdigit()]
        if partes >= [2, 20]:
            ok(f"Docker Compose {versao}")
        else:
            erro(f"Docker Compose {versao}: precisa do 2.20 ou mais novo (por causa do include do compose.yaml).")
            tudo = False
    else:
        erro("Docker Compose v2 não encontrado.")
        tudo = False
    ok(f"Python {sys.version.split()[0]}")
    for porta in (8000, 8080):
        import socket
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", porta)) == 0:
                aviso(f"A porta {porta} já está em uso (pode ser o próprio laboratório no ar).")
    if not os.environ.get("ANTHROPIC_API_KEY"):
        aviso("ANTHROPIC_API_KEY não definida: só os exemplos de agentes (agentic, signal_driven, cellular) precisam dela.")
    sys.exit(0 if tudo else 1)


def menu():
    arq = menu_arquitetura()
    acoes = [("subir", "subir (infraestrutura + laboratório + docs)"), ("logs", "ver os logs do laboratório"),
             ("testar", "rodar a verificação e os testes"), ("shell", "abrir um terminal no laboratório"),
             ("descer", "parar")]
    print(cor(f"\n{ARQUITETURAS[arq]['nome']}", "1"))
    for i, (_, rotulo) in enumerate(acoes, 1):
        print(f"  {i}. {rotulo}")
    r = input("O que fazer? [1] ").strip() or "1"
    acao = acoes[int(r) - 1][0] if r.isdigit() and 1 <= int(r) <= len(acoes) else "subir"
    broker = None
    if acao == "subir" and arq in ("signal_driven", "cellular"):
        b = input(f"Broker do Signal Stream ({'/'.join(BROKERS)}) [nats]: ").strip() or "nats"
        broker = b if b in BROKERS else "nats"
    ns = argparse.Namespace(arquitetura=arq, broker=broker, sem_build=False, sem_portal=False, servico=None,
                            todas=False, limpar=False)
    {"subir": cmd_subir, "logs": cmd_logs, "testar": cmd_testar, "shell": cmd_shell, "descer": cmd_descer}[acao](ns)


def main():
    p = argparse.ArgumentParser(prog="cinema", description="Laboratório do Nosso Cinema: sobe cada arquitetura do livro.",
                                formatter_class=argparse.RawDescriptionHelpFormatter,
                                epilog="Arquiteturas: " + ", ".join(ARQUITETURAS))
    sub = p.add_subparsers(dest="comando")
    sub.add_parser("listar", help="as arquiteturas e o que cada uma sobe").set_defaults(f=cmd_listar)
    s = sub.add_parser("subir", help="sobe a infraestrutura, o laboratório e o portal de docs")
    s.add_argument("arquitetura", nargs="?")
    s.add_argument("--broker", choices=BROKERS, help="broker do Signal Stream (signal_driven e cellular); padrão: nats")
    s.add_argument("--sem-build", action="store_true", help="não reconstrói a imagem do laboratório")
    s.add_argument("--sem-portal", action="store_true", help="não sobe o portal de docs")
    s.set_defaults(f=cmd_subir)
    s = sub.add_parser("descer", help="para a arquitetura (ou todas)")
    s.add_argument("arquitetura", nargs="?")
    s.add_argument("--todas", action="store_true")
    s.add_argument("--limpar", action="store_true", help="apaga também os volumes (dados)")
    s.set_defaults(f=cmd_descer)
    sub.add_parser("status", help="o que está no ar").set_defaults(f=cmd_status)
    s = sub.add_parser("logs", help="acompanha os logs (do laboratório, ou de um serviço)")
    s.add_argument("arquitetura", nargs="?")
    s.add_argument("servico", nargs="?", help="ex.: kafka, nats, postgres; padrão: laboratorio")
    s.set_defaults(f=cmd_logs)
    s = sub.add_parser("testar", help="roda a verificação e os testes da arquitetura")
    s.add_argument("arquitetura", nargs="?")
    s.set_defaults(f=cmd_testar)
    s = sub.add_parser("shell", help="abre um terminal dentro do laboratório")
    s.add_argument("arquitetura", nargs="?")
    s.set_defaults(f=cmd_shell)
    sub.add_parser("docs", help="regera a documentação das APIs (docs/api)").set_defaults(f=cmd_docs)
    sub.add_parser("portal", help="sobe só o portal de docs em :8080").set_defaults(f=cmd_portal)
    sub.add_parser("doutor", help="confere se o Docker e o Compose estão prontos").set_defaults(f=cmd_doutor)
    a = p.parse_args()
    if not a.comando:
        try:
            menu()
        except (KeyboardInterrupt, EOFError):
            print()
        return
    a.f(a)


if __name__ == "__main__":
    main()
