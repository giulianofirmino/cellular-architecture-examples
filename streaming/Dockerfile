# Gerado por laboratorio/gerar_compose.py a partir de laboratorio/arquiteturas.json.
# Não edite à mão: mude o manifesto (ou os imports) e rode `python cinema.py gerar`.

# Imagens dos serviços de Streaming: um estágio por serviço, cada um com só o seu código.
#   docker build -f streaming/Dockerfile --target <serviço> .     (o compose.yaml desta pasta faz isso)

FROM python:3.11-slim AS base
ENV PYTHONPATH=/exemplos:/exemplos/signal_driven:/exemplos/.gerado \
    PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /exemplos
# as bibliotecas da arquitetura (o Apache Airflow fica de fora: é muito pesado para o laboratório)
COPY streaming/requirements.txt /tmp/req/streaming/requirements.txt
RUN sed -i '/^apache-airflow/d' /tmp/req/streaming/requirements.txt \
 && pip install --no-cache-dir -r /tmp/req/streaming/requirements.txt
RUN pip install --no-cache-dir grpcio-tools
# os stubs gRPC, gerados dos .proto
COPY request_driven/proto/nosso_cinema.proto streaming/proto/streaming.proto /tmp/proto/
RUN mkdir -p .gerado && python -m grpc_tools.protoc -I/tmp/proto --python_out=.gerado --grpc_python_out=.gerado /tmp/proto/nosso_cinema.proto /tmp/proto/streaming.proto
# o núcleo comum a todos os serviços e o runtime do laboratório
COPY comum/ comum/
COPY nosso_cinema/ nosso_cinema/
COPY laboratorio/__init__.py laboratorio/servidor.py laboratorio/servico.py laboratorio/
COPY streaming/__init__.py streaming/
ENV ARQUITETURA=streaming
EXPOSE 8000
CMD ["python", "-m", "laboratorio.servidor", "laboratorio.servico", "--porta", "8000"]

# streaming: streaming + 2 arquivos que ele importa de fora
FROM base AS streaming
COPY streaming/ streaming/
COPY agentic/__init__.py agentic/_ausente.py agentic/
COPY docs/api/streaming/streaming.openapi.json docs/api/streaming/
ENV SERVICO=streaming PASTA=streaming

# testes: o repositório inteiro, para verificar os exemplos e rodar os testes da arquitetura
FROM base AS testes
RUN pip install --no-cache-dir nats-py==2.9.0
COPY . .
CMD ["python", "-m", "laboratorio.testar"]
