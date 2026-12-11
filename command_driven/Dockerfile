# Gerado por laboratorio/gerar_compose.py a partir de laboratorio/arquiteturas.json.
# Não edite à mão: mude o manifesto (ou os imports) e rode `python cinema.py gerar`.

# Imagens dos serviços de Command-Driven: um estágio por serviço, cada um com só o seu código.
#   docker build -f command_driven/Dockerfile --target <serviço> .     (o compose.yaml desta pasta faz isso)

FROM python:3.11-slim AS base
ENV PYTHONPATH=/exemplos:/exemplos/signal_driven:/exemplos/.gerado \
    PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /exemplos
# as bibliotecas da arquitetura (o Apache Airflow fica de fora: é muito pesado para o laboratório)
COPY command_driven/requirements.txt /tmp/req/command_driven/requirements.txt
RUN sed -i '/^apache-airflow/d' /tmp/req/command_driven/requirements.txt \
 && pip install --no-cache-dir -r /tmp/req/command_driven/requirements.txt
RUN pip install --no-cache-dir grpcio-tools
# os stubs gRPC, gerados dos .proto
COPY request_driven/proto/nosso_cinema.proto streaming/proto/streaming.proto /tmp/proto/
RUN mkdir -p .gerado && python -m grpc_tools.protoc -I/tmp/proto --python_out=.gerado --grpc_python_out=.gerado /tmp/proto/nosso_cinema.proto /tmp/proto/streaming.proto
# o núcleo comum a todos os serviços e o runtime do laboratório
COPY comum/ comum/
COPY nosso_cinema/ nosso_cinema/
COPY laboratorio/__init__.py laboratorio/servidor.py laboratorio/servico.py laboratorio/
COPY command_driven/__init__.py command_driven/
ENV ARQUITETURA=command_driven
EXPOSE 8000
CMD ["python", "-m", "laboratorio.servidor", "laboratorio.servico", "--porta", "8000"]

# checkout-bff: command_driven/checkout_bff
FROM base AS checkout-bff
COPY command_driven/checkout_bff/ command_driven/checkout_bff/
COPY docs/api/command_driven/checkout-bff.asyncapi.json docs/api/command_driven/checkout-bff.openapi.json docs/api/command_driven/
ENV SERVICO=checkout-bff PASTA=command_driven/checkout_bff

# compra-ingressos: command_driven/compra_ingressos
FROM base AS compra-ingressos
COPY command_driven/compra_ingressos/ command_driven/compra_ingressos/
COPY docs/api/command_driven/compra-ingressos.asyncapi.json docs/api/command_driven/
ENV SERVICO=compra-ingressos PASTA=command_driven/compra_ingressos

# carrinho-compras: command_driven/carrinho_compras
FROM base AS carrinho-compras
COPY command_driven/carrinho_compras/ command_driven/carrinho_compras/
COPY docs/api/command_driven/carrinho-compras.asyncapi.json docs/api/command_driven/
ENV SERVICO=carrinho-compras PASTA=command_driven/carrinho_compras

# meus-ingressos-vas: command_driven/meus_ingressos_vas
FROM base AS meus-ingressos-vas
COPY command_driven/meus_ingressos_vas/ command_driven/meus_ingressos_vas/
COPY docs/api/command_driven/meus-ingressos-vas.asyncapi.json docs/api/command_driven/meus-ingressos-vas.openapi.json docs/api/command_driven/
ENV SERVICO=meus-ingressos-vas PASTA=command_driven/meus_ingressos_vas

# roteador-comandos: command_driven/roteador_comandos
FROM base AS roteador-comandos
COPY command_driven/roteador_comandos/ command_driven/roteador_comandos/
COPY docs/api/command_driven/roteador-comandos.asyncapi.json docs/api/command_driven/
ENV SERVICO=roteador-comandos PASTA=command_driven/roteador_comandos

# subscriber-pagamentos: command_driven/subscriber_pagamentos
FROM base AS subscriber-pagamentos
COPY command_driven/subscriber_pagamentos/ command_driven/subscriber_pagamentos/
COPY docs/api/command_driven/subscriber-pagamentos.asyncapi.json docs/api/command_driven/
ENV SERVICO=subscriber-pagamentos PASTA=command_driven/subscriber_pagamentos

# re-executor-pagamentos: command_driven/re_executor_pagamentos
FROM base AS re-executor-pagamentos
COPY command_driven/re_executor_pagamentos/ command_driven/re_executor_pagamentos/
COPY docs/api/command_driven/re-executor-pagamentos.asyncapi.json docs/api/command_driven/
ENV SERVICO=re-executor-pagamentos PASTA=command_driven/re_executor_pagamentos

# agente-atendimento: command_driven/agente_atendimento + 4 arquivos que ele importa de fora
FROM base AS agente-atendimento
COPY command_driven/agente_atendimento/ command_driven/agente_atendimento/
COPY agentic/__init__.py agentic/_ausente.py agentic/mensageria.py agentic/modelos.py agentic/
COPY docs/api/command_driven/agente-atendimento.asyncapi.json docs/api/command_driven/
ENV SERVICO=agente-atendimento PASTA=command_driven/agente_atendimento

# servidor-a2a: command_driven/servidor_a2a + 3 arquivos que ele importa de fora
FROM base AS servidor-a2a
COPY command_driven/servidor_a2a/ command_driven/servidor_a2a/
COPY agentic/__init__.py agentic/
COPY agentic/protocolos/__init__.py agentic/protocolos/a2a_servidor.py agentic/protocolos/
COPY docs/api/command_driven/servidor-a2a.asyncapi.json docs/api/command_driven/servidor-a2a.openapi.json docs/api/command_driven/
ENV SERVICO=servidor-a2a PASTA=command_driven/servidor_a2a

# servidor-mcp: command_driven/servidor_mcp
FROM base AS servidor-mcp
COPY command_driven/servidor_mcp/ command_driven/servidor_mcp/
COPY docs/api/command_driven/servidor-mcp.asyncapi.json docs/api/command_driven/servidor-mcp.openapi.json docs/api/command_driven/
ENV SERVICO=servidor-mcp PASTA=command_driven/servidor_mcp

# testes: o repositório inteiro, para verificar os exemplos e rodar os testes da arquitetura
FROM base AS testes
RUN pip install --no-cache-dir nats-py==2.9.0
COPY . .
CMD ["python", "-m", "laboratorio.testar"]
