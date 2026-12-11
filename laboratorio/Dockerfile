# Imagem do laboratório: Python 3.11 com as bibliotecas de uma arquitetura.
#   docker build -f laboratorio/Dockerfile --build-arg ARQUITETURA=event_driven .
# A CLI (python cinema.py subir <arquitetura>) faz esse build sozinha.
FROM python:3.11-slim

ARG ARQUITETURA=monolithic
ENV ARQUITETURA=${ARQUITETURA} \
    PYTHONPATH=/exemplos:/exemplos/signal_driven:/exemplos/.gerado \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /exemplos

# Só os requirements primeiro: o pip só roda de novo quando eles mudam.
COPY agentic/requirements.txt agentic/requirements.txt
COPY cellular/requirements.txt cellular/requirements.txt
COPY command_driven/requirements.txt command_driven/requirements.txt
COPY event_driven/requirements.txt event_driven/requirements.txt
COPY message_driven/requirements.txt message_driven/requirements.txt
COPY micro_frontends/requirements.txt micro_frontends/requirements.txt
COPY microservice/requirements.txt microservice/requirements.txt
COPY monolithic/requirements.txt monolithic/requirements.txt
COPY request_driven/requirements.txt request_driven/requirements.txt
COPY signal_driven/requirements.txt signal_driven/requirements.txt
COPY streaming/requirements.txt streaming/requirements.txt

# O Apache Airflow (só para as DAGs da Information Cell) fica de fora: é muito pesado para o laboratório.
RUN set -e; req="$ARQUITETURA/requirements.txt"; \
    if [ -f "$req" ]; then \
      cd "$ARQUITETURA" && grep -v '^apache-airflow' requirements.txt > /tmp/requirements.txt && \
      pip install --no-cache-dir -r /tmp/requirements.txt; \
    else echo "sem requirements para $ARQUITETURA: só a biblioteca padrão"; fi; \
    pip install --no-cache-dir nats-py==2.9.0 grpcio-tools pyyaml

# O código entra na imagem, e o compose também monta a pasta do repositório por cima:
# o que você editar no seu computador vale na hora dentro do laboratório.
COPY . .

EXPOSE 8000
CMD ["python", "-m", "laboratorio.entrada"]
