# Gerado por laboratorio/gerar_compose.py a partir de laboratorio/arquiteturas.json.
# Não edite à mão: mude o manifesto (ou os imports) e rode `python cinema.py gerar`.

# Imagens dos serviços de Micro Frontends: um estágio por serviço, cada um com só o seu código.
#   docker build -f micro_frontends/Dockerfile --target <serviço> .     (o compose.yaml desta pasta faz isso)

FROM python:3.11-slim AS base
ENV PYTHONPATH=/exemplos:/exemplos/signal_driven:/exemplos/.gerado \
    PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /exemplos
# as bibliotecas da arquitetura (o Apache Airflow fica de fora: é muito pesado para o laboratório)
COPY micro_frontends/requirements.txt /tmp/req/micro_frontends/requirements.txt
RUN sed -i '/^apache-airflow/d' /tmp/req/micro_frontends/requirements.txt \
 && pip install --no-cache-dir -r /tmp/req/micro_frontends/requirements.txt
# o núcleo comum a todos os serviços e o runtime do laboratório
COPY comum/ comum/
COPY nosso_cinema/ nosso_cinema/
COPY laboratorio/__init__.py laboratorio/servidor.py laboratorio/servico.py laboratorio/
COPY micro_frontends/__init__.py micro_frontends/
ENV ARQUITETURA=micro_frontends
EXPOSE 8000
CMD ["python", "-m", "laboratorio.servidor", "laboratorio.servico", "--porta", "8000"]

# shell: micro_frontends/shell
FROM base AS shell
COPY micro_frontends/shell/ micro_frontends/shell/
COPY docs/api/micro_frontends/shell.openapi.json docs/api/micro_frontends/
ENV SERVICO=shell PASTA=micro_frontends/shell

# testes: o repositório inteiro, para verificar os exemplos e rodar os testes da arquitetura
FROM base AS testes
RUN pip install --no-cache-dir grpcio-tools
RUN pip install --no-cache-dir nats-py==2.9.0
COPY . .
CMD ["python", "-m", "laboratorio.testar"]
