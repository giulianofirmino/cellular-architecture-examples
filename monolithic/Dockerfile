# Gerado por laboratorio/gerar_compose.py a partir de laboratorio/arquiteturas.json.
# Não edite à mão: mude o manifesto (ou os imports) e rode `python cinema.py gerar`.

# Imagens dos serviços de Monolithic: um estágio por serviço, cada um com só o seu código.
#   docker build -f monolithic/Dockerfile --target <serviço> .     (o compose.yaml desta pasta faz isso)

FROM python:3.11-slim AS base
ENV PYTHONPATH=/exemplos:/exemplos/signal_driven:/exemplos/.gerado \
    PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /exemplos
# as bibliotecas da arquitetura (o Apache Airflow fica de fora: é muito pesado para o laboratório)
COPY monolithic/requirements.txt /tmp/req/monolithic/requirements.txt
RUN sed -i '/^apache-airflow/d' /tmp/req/monolithic/requirements.txt \
 && pip install --no-cache-dir -r /tmp/req/monolithic/requirements.txt
# o núcleo comum a todos os serviços e o runtime do laboratório
COPY comum/ comum/
COPY nosso_cinema/ nosso_cinema/
COPY laboratorio/__init__.py laboratorio/servidor.py laboratorio/servico.py laboratorio/
COPY monolithic/__init__.py monolithic/
ENV ARQUITETURA=monolithic
EXPOSE 8000
CMD ["python", "-m", "laboratorio.servidor", "laboratorio.servico", "--porta", "8000"]

# monolito: monolithic
FROM base AS monolito
COPY monolithic/ monolithic/
COPY laboratorio/apps/__init__.py laboratorio/apps/monolithic.py laboratorio/apps/
COPY docs/api/monolithic/monolito.openapi.json docs/api/monolithic/
ENV SERVICO=monolito PASTA=monolithic EXECUTAVEL=laboratorio.apps.monolithic

# testes: o repositório inteiro, para verificar os exemplos e rodar os testes da arquitetura
FROM base AS testes
RUN pip install --no-cache-dir grpcio-tools
RUN pip install --no-cache-dir nats-py==2.9.0
COPY . .
CMD ["python", "-m", "laboratorio.testar"]
