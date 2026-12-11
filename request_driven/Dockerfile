# Gerado por laboratorio/gerar_compose.py a partir de laboratorio/arquiteturas.json.
# Não edite à mão: mude o manifesto (ou os imports) e rode `python cinema.py gerar`.

# Imagens dos serviços de Request-Driven: um estágio por serviço, cada um com só o seu código.
#   docker build -f request_driven/Dockerfile --target <serviço> .     (o compose.yaml desta pasta faz isso)

FROM python:3.11-slim AS base
ENV PYTHONPATH=/exemplos:/exemplos/signal_driven:/exemplos/.gerado \
    PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /exemplos
# as bibliotecas da arquitetura (o Apache Airflow fica de fora: é muito pesado para o laboratório)
COPY request_driven/requirements.txt /tmp/req/request_driven/requirements.txt
RUN sed -i '/^apache-airflow/d' /tmp/req/request_driven/requirements.txt \
 && pip install --no-cache-dir -r /tmp/req/request_driven/requirements.txt
RUN pip install --no-cache-dir grpcio-tools
# os stubs gRPC, gerados dos .proto
COPY request_driven/proto/nosso_cinema.proto streaming/proto/streaming.proto /tmp/proto/
RUN mkdir -p .gerado && python -m grpc_tools.protoc -I/tmp/proto --python_out=.gerado --grpc_python_out=.gerado /tmp/proto/nosso_cinema.proto /tmp/proto/streaming.proto
# o núcleo comum a todos os serviços e o runtime do laboratório
COPY comum/ comum/
COPY nosso_cinema/ nosso_cinema/
COPY laboratorio/__init__.py laboratorio/servidor.py laboratorio/servico.py laboratorio/
COPY request_driven/__init__.py request_driven/
ENV ARQUITETURA=request_driven
EXPOSE 8000
CMD ["python", "-m", "laboratorio.servidor", "laboratorio.servico", "--porta", "8000"]

# bff: request_driven/bff + 2 arquivos que ele importa de fora
FROM base AS bff
COPY request_driven/bff/ request_driven/bff/
COPY request_driven/__init__.py request_driven/stubs.py request_driven/
COPY docs/api/request_driven/bff.openapi.json docs/api/request_driven/
ENV SERVICO=bff PASTA=request_driven/bff

# app-bff: request_driven/app_bff
FROM base AS app-bff
COPY request_driven/app_bff/ request_driven/app_bff/
COPY docs/api/request_driven/app-bff.openapi.json docs/api/request_driven/
ENV SERVICO=app-bff PASTA=request_driven/app_bff

# orchestration-control: request_driven/orchestration_control
FROM base AS orchestration-control
COPY request_driven/orchestration_control/ request_driven/orchestration_control/
COPY docs/api/request_driven/orchestration-control.openapi.json docs/api/request_driven/
ENV SERVICO=orchestration-control PASTA=request_driven/orchestration_control

# compra-ingressos: request_driven/compra_ingressos + 2 arquivos que ele importa de fora
FROM base AS compra-ingressos
COPY request_driven/compra_ingressos/ request_driven/compra_ingressos/
COPY request_driven/__init__.py request_driven/stubs.py request_driven/
COPY docs/api/request_driven/compra-ingressos.openapi.json docs/api/request_driven/
ENV SERVICO=compra-ingressos PASTA=request_driven/compra_ingressos

# carrinho-compras: request_driven/carrinho_compras
FROM base AS carrinho-compras
COPY request_driven/carrinho_compras/ request_driven/carrinho_compras/
COPY docs/api/request_driven/carrinho-compras.openapi.json docs/api/request_driven/
ENV SERVICO=carrinho-compras PASTA=request_driven/carrinho_compras

# emissao-ingressos: request_driven/emissao_ingressos + 2 arquivos que ele importa de fora
FROM base AS emissao-ingressos
COPY request_driven/emissao_ingressos/ request_driven/emissao_ingressos/
COPY request_driven/__init__.py request_driven/stubs.py request_driven/
ENV SERVICO=emissao-ingressos PASTA=request_driven/emissao_ingressos

# gestao-filmes: request_driven/gestao_filmes + 2 arquivos que ele importa de fora
FROM base AS gestao-filmes
COPY request_driven/gestao_filmes/ request_driven/gestao_filmes/
COPY request_driven/__init__.py request_driven/stubs.py request_driven/
ENV SERVICO=gestao-filmes PASTA=request_driven/gestao_filmes

# meus-ingressos-vas: request_driven/meus_ingressos_vas
FROM base AS meus-ingressos-vas
COPY request_driven/meus_ingressos_vas/ request_driven/meus_ingressos_vas/
COPY docs/api/request_driven/meus-ingressos-vas.openapi.json docs/api/request_driven/
ENV SERVICO=meus-ingressos-vas PASTA=request_driven/meus_ingressos_vas

# sessao-vas: request_driven/sessao_vas
FROM base AS sessao-vas
COPY request_driven/sessao_vas/ request_driven/sessao_vas/
COPY docs/api/request_driven/sessao-vas.openapi.json docs/api/request_driven/
ENV SERVICO=sessao-vas PASTA=request_driven/sessao_vas

# testes: o repositório inteiro, para verificar os exemplos e rodar os testes da arquitetura
FROM base AS testes
RUN pip install --no-cache-dir nats-py==2.9.0
COPY . .
CMD ["python", "-m", "laboratorio.testar"]
