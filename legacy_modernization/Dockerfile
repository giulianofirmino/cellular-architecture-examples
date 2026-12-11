# Gerado por laboratorio/gerar_compose.py a partir de laboratorio/arquiteturas.json.
# Não edite à mão: mude o manifesto (ou os imports) e rode `python cinema.py gerar`.

# Imagens dos serviços de Legacy Modernization: um estágio por serviço, cada um com só o seu código.
#   docker build -f legacy_modernization/Dockerfile --target <serviço> .     (o compose.yaml desta pasta faz isso)

FROM python:3.11-slim AS base
ENV PYTHONPATH=/exemplos:/exemplos/signal_driven:/exemplos/.gerado \
    PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /exemplos
# o núcleo comum a todos os serviços e o runtime do laboratório
COPY comum/ comum/
COPY nosso_cinema/ nosso_cinema/
COPY laboratorio/__init__.py laboratorio/servidor.py laboratorio/servico.py laboratorio/
COPY legacy_modernization/__init__.py legacy_modernization/
ENV ARQUITETURA=legacy_modernization
EXPOSE 8000
CMD ["python", "-m", "laboratorio.servidor", "laboratorio.servico", "--porta", "8000"]

# bilheteria: legacy_modernization/bilheteria
FROM base AS bilheteria
COPY legacy_modernization/bilheteria/ legacy_modernization/bilheteria/
COPY docs/api/legacy_modernization/bilheteria.openapi.json docs/api/legacy_modernization/
ENV SERVICO=bilheteria PASTA=legacy_modernization/bilheteria

# testes: o repositório inteiro, para verificar os exemplos e rodar os testes da arquitetura
FROM base AS testes
RUN pip install --no-cache-dir grpcio-tools
RUN pip install --no-cache-dir nats-py==2.9.0
COPY . .
CMD ["python", "-m", "laboratorio.testar"]
