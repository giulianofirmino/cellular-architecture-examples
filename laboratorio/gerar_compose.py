"""Gera o compose.yaml e o Dockerfile de cada arquitetura, a partir de laboratorio/arquiteturas.json.

    python laboratorio/gerar_compose.py          (ou: python cinema.py gerar)

Para cada arquitetura (event_driven/, signal_driven/...):
- <arquitetura>/Dockerfile: um estágio `base` (Python, as bibliotecas da arquitetura, o núcleo comum e o
  runtime do laboratório) e um estágio por serviço, que copia só o código daquele serviço e o que ele importa
  de fora da sua pasta. As dependências são descobertas seguindo os imports, a partir da pasta do serviço.
  O estágio `testes` copia o repositório inteiro, para verificar os exemplos e rodar os testes.
- <arquitetura>/compose.yaml: a infraestrutura da arquitetura (estendida de infra/servicos.yaml), um contêiner
  por serviço, na sua própria porta, o portal de docs e o contêiner de testes (perfil `testes`).
Rode de novo sempre que mudar o manifesto ou os imports de um serviço; não edite os arquivos gerados à mão.
"""
from __future__ import annotations

import ast
import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parents[1]
ARQUITETURAS = json.loads((RAIZ / "laboratorio" / "arquiteturas.json").read_text(encoding="utf-8"))
SEMPRE = ("comum", "nosso_cinema")                       # o núcleo comum vai para todas as imagens (estágio base)
INTEIROS = ("signal_driven/signals",)                    # carregam módulos pelo nome (signals.nats:NatsBus): vão inteiros
CABECALHO = ("# Gerado por laboratorio/gerar_compose.py a partir de laboratorio/arquiteturas.json.\n"
             "# Não edite à mão: mude o manifesto (ou os imports) e rode `python cinema.py gerar`.\n")
AMBIENTE = {
    "KAFKA": "kafka:9092", "MONGO": "mongodb://mongo:27017",
    "DATABASE_URL_POSTGRES": "postgresql://cinema:cinema@postgres:5432/cinema",
    "ESDB_URI": "esdb://eventstore:2113?tls=false", "NATS_URL": "nats://nats:4222",
    "SIGNAL_INBOX": "${SIGNAL_INBOX:-nats}", "SIGNAL_REGISTRY": "${SIGNAL_REGISTRY:-http://registry:8000}",
    "ANTHROPIC_API_KEY": "${ANTHROPIC_API_KEY:-}", "VOYAGE_API_KEY": "${VOYAGE_API_KEY:-}",
    "PORTAL": "http://localhost:8080",
}


def arquivo_do_modulo(modulo: str) -> pathlib.Path | None:
    partes = modulo.split(".")
    bases = [RAIZ] + ([RAIZ / "signal_driven"] if partes[0] == "signals" else [])
    for base in bases:
        caminho = base.joinpath(*partes)
        if caminho.with_suffix(".py").is_file():
            return caminho.with_suffix(".py")
        if (caminho / "__init__.py").is_file():
            return caminho / "__init__.py"
    return None


def imports_do_arquivo(arquivo: pathlib.Path) -> set[str]:
    try:
        arvore = ast.parse(arquivo.read_text(encoding="utf-8"))
    except SyntaxError:
        return set()
    rel = arquivo.relative_to(RAIZ)
    if rel.parts[0] == "signal_driven" and len(rel.parts) > 1 and rel.parts[1] == "signals":
        pacote = ["signals"] + list(rel.parts[2:-1])     # a biblioteca signals é importada como `signals`
    else:
        pacote = list(rel.parts[:-1])
    modulos = set()
    for no in ast.walk(arvore):
        if isinstance(no, ast.Import):
            modulos |= {n.name for n in no.names}
        elif isinstance(no, ast.ImportFrom):
            if no.level:
                base = pacote[: len(pacote) - no.level + 1]
                raiz_mod = ".".join(base + ([no.module] if no.module else []))
            else:
                raiz_mod = no.module or ""
            modulos.add(raiz_mod)
            modulos |= {f"{raiz_mod}.{n.name}" for n in no.names}       # from x import submodulo
    return {m for m in modulos if m}


def dependencias(pasta: str, extras: list[str] = ()) -> list[pathlib.Path]:
    """Os arquivos de fora da pasta do serviço (e do núcleo comum) que ele importa, direta ou indiretamente."""
    dentro = RAIZ / pasta
    pendentes = [p for p in (dentro.rglob("*.py") if dentro.is_dir() else []) if "testes" not in p.parts]
    pendentes += [arquivo_do_modulo(m) for m in extras if arquivo_do_modulo(m)]
    vistos, fora = set(), set()
    while pendentes:
        arquivo = pendentes.pop()
        if arquivo in vistos:
            continue
        vistos.add(arquivo)
        for modulo in imports_do_arquivo(arquivo):
            alvo = arquivo_do_modulo(modulo)
            if alvo is None:
                continue
            rel = alvo.relative_to(RAIZ)
            if alvo.is_relative_to(dentro):
                continue
            if rel.parts[0] in SEMPRE:                  # já está na imagem base, mas o que ele importa pode não estar
                pendentes.append(alvo)
                continue
            fora.add(alvo)
            pendentes.append(alvo)
            pai = alvo.parent                                            # os __init__.py dos pacotes
            while pai != RAIZ:
                if (pai / "__init__.py").is_file():
                    fora.add(pai / "__init__.py")
                pai = pai.parent
    for pacote in INTEIROS:                                    # um arquivo do pacote leva o pacote inteiro
        if any(a.is_relative_to(RAIZ / pacote) for a in fora):
            fora |= {a for a in (RAIZ / pacote).glob("*.py")}
    return sorted(fora)


def copias(arquivos: list[pathlib.Path]) -> list[str]:
    """Agrupa os arquivos por pasta: uma linha COPY por pasta de destino."""
    por_pasta: dict[str, list[str]] = {}
    for a in arquivos:
        rel = a.relative_to(RAIZ).as_posix()
        por_pasta.setdefault(rel.rsplit("/", 1)[0], []).append(rel)
    return [f"COPY {' '.join(sorted(fs))} {pasta}/" for pasta, fs in sorted(por_pasta.items())]


def requisitos(arq: str) -> tuple[list[str], str]:
    """As linhas que copiam os requirements da arquitetura (e os que ela inclui com -r) e o comando do pip."""
    req = RAIZ / arq / "requirements.txt"
    if not req.exists():
        return [], ""
    arquivos = [req]
    for linha in req.read_text(encoding="utf-8").splitlines():
        if linha.strip().startswith("-r"):
            arquivos.append((req.parent / linha.split()[1]).resolve())
    linhas = [f"COPY {a.relative_to(RAIZ).as_posix()} /tmp/req/{a.relative_to(RAIZ).as_posix()}" for a in arquivos]
    pip = (f"RUN sed -i '/^apache-airflow/d' /tmp/req/{arq}/requirements.txt \\\n"
           f" && pip install --no-cache-dir -r /tmp/req/{arq}/requirements.txt")
    return linhas, pip


def precisa_grpc(arq: str, deps_por_servico: dict[str, list[pathlib.Path]]) -> bool:
    req = (RAIZ / arq / "requirements.txt")
    usa = req.exists() and "grpc" in req.read_text(encoding="utf-8")
    return usa or any(d.name == "stubs.py" for ds in deps_por_servico.values() for d in ds)


def dockerfile(arq: str) -> str:
    info = ARQUITETURAS[arq]
    servicos = info["servicos"]
    deps = {s: dependencias(d["pasta"], [d["executavel"]] if d.get("executavel") else []) for s, d in servicos.items()}
    linhas_req, pip = requisitos(arq)
    grpc = precisa_grpc(arq, deps)
    l = [CABECALHO,
         f"# Imagens dos serviços de {info['nome']}: um estágio por serviço, cada um com só o seu código.",
         f"#   docker build -f {arq}/Dockerfile --target <serviço> .     (o compose.yaml desta pasta faz isso)", "",
         "FROM python:3.11-slim AS base",
         "ENV PYTHONPATH=/exemplos:/exemplos/signal_driven:/exemplos/.gerado \\",
         "    PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1",
         "WORKDIR /exemplos"]
    if linhas_req:
        l += ["# as bibliotecas da arquitetura (o Apache Airflow fica de fora: é muito pesado para o laboratório)"] + linhas_req + [pip]
    if grpc:
        l += ["RUN pip install --no-cache-dir grpcio-tools",
              "# os stubs gRPC, gerados dos .proto",
              "COPY request_driven/proto/nosso_cinema.proto streaming/proto/streaming.proto /tmp/proto/",
              "RUN mkdir -p .gerado && python -m grpc_tools.protoc -I/tmp/proto --python_out=.gerado --grpc_python_out=.gerado "
              "/tmp/proto/nosso_cinema.proto /tmp/proto/streaming.proto"]
    l += ["# o núcleo comum a todos os serviços e o runtime do laboratório",
          "COPY comum/ comum/",
          "COPY nosso_cinema/ nosso_cinema/",
          "COPY laboratorio/__init__.py laboratorio/servidor.py laboratorio/servico.py laboratorio/",
          f"COPY {arq}/__init__.py {arq}/",
          f"ENV ARQUITETURA={arq}",
          "EXPOSE 8000",
          'CMD ["python", "-m", "laboratorio.servidor", "laboratorio.servico", "--porta", "8000"]', ""]
    for servico, d in servicos.items():
        pasta = d["pasta"]
        docs = sorted((RAIZ / "docs" / "api" / arq).glob(f"{servico}.*json"))
        l += [f"# {servico}: {pasta}" + (f" + {len(deps[servico])} arquivos que ele importa de fora" if deps[servico] else ""),
              f"FROM base AS {servico}"]
        if pasta == arq:
            l.append(f"COPY {arq}/ {arq}/")
        else:
            l.append(f"COPY {pasta}/ {pasta}/")
        l += copias(deps[servico])
        if d.get("executavel"):
            modulo = pathlib.Path(*d["executavel"].split(".")).with_suffix(".py").as_posix()
            l.append(f"COPY laboratorio/apps/__init__.py {modulo} laboratorio/apps/")
        if docs:
            l.append(f"COPY {' '.join(x.relative_to(RAIZ).as_posix() for x in docs)} docs/api/{arq}/")
        env = f"ENV SERVICO={servico} PASTA={pasta}" + (f" EXECUTAVEL={d['executavel']}" if d.get("executavel") else "")
        l += [env, ""]
    l += ["# testes: o repositório inteiro, para verificar os exemplos e rodar os testes da arquitetura",
          "FROM base AS testes"]
    if not grpc:
        l.append("RUN pip install --no-cache-dir grpcio-tools")
    if arq not in ("signal_driven", "cellular"):
        l.append("RUN pip install --no-cache-dir nats-py==2.9.0")
    l += ["COPY . .", 'CMD ["python", "-m", "laboratorio.testar"]', ""]
    return "\n".join(l)


def yaml_str(v) -> str:
    return json.dumps(v, ensure_ascii=False)


def compose(arq: str) -> str:
    info = ARQUITETURAS[arq]
    nome_projeto = "cinema-" + arq.replace("_", "-")
    l = [CABECALHO,
         f"# {info['nome']}: {info['descricao']}",
         f"# Subir:  python cinema.py subir {arq}        (ou: docker compose -f {arq}/compose.yaml up -d --build)",
         f"# Testar: python cinema.py testar {arq}       (ou: docker compose -f {arq}/compose.yaml run --rm testes)",
         f"name: {nome_projeto}", "",
         "x-ambiente: &ambiente"]
    l += [f"  {k}: {yaml_str(v)}" for k, v in AMBIENTE.items()]
    l += ["", "services:"]
    if info["infra"]:
        l.append("  # infraestrutura")
    for s in info["infra"]:
        l += [f"  {s}:", f"    extends: {{ file: ../infra/servicos.yaml, service: {s} }}"]
    l += ["", "  # um contêiner por serviço, cada um com a sua imagem e a sua porta"]
    for servico, d in info["servicos"].items():
        l += [f"  {servico}:",
              f"    build: {{ context: .., dockerfile: {arq}/Dockerfile, target: {servico} }}",
              f"    image: nosso-cinema/{arq.replace('_', '-')}-{servico}",
              "    environment: *ambiente",
              f"    ports: [\"{d['porta']}:8000\"]          # http://localhost:{d['porta']}/_saude"]
    l += ["", "  # o portal com a documentação das APIs: http://localhost:8080",
          "  docs:", "    extends: { file: ../infra/servicos.yaml, service: docs }", "",
          "  # verificação e testes da arquitetura: python cinema.py testar " + arq,
          "  testes:",
          f"    build: {{ context: .., dockerfile: {arq}/Dockerfile, target: testes }}",
          f"    image: nosso-cinema/{arq.replace('_', '-')}-testes",
          "    profiles: [testes]",
          "    environment: *ambiente"]
    if info["infra"]:
        l.append(f"    depends_on: [{', '.join(info['infra'])}]")
    return "\n".join(l) + "\n"


def main():
    for arq in ARQUITETURAS:
        (RAIZ / arq / "Dockerfile").write_text(dockerfile(arq), encoding="utf-8")
        (RAIZ / arq / "compose.yaml").write_text(compose(arq), encoding="utf-8")
        n = len(ARQUITETURAS[arq]["servicos"])
        print(f"{arq}/compose.yaml e {arq}/Dockerfile: {n} serviço{'s' if n > 1 else ''}"
              f"{', infraestrutura: ' + ', '.join(ARQUITETURAS[arq]['infra']) if ARQUITETURAS[arq]['infra'] else ''}")


if __name__ == "__main__":
    sys.exit(main())
