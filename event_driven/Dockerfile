# Gerado por laboratorio/gerar_compose.py a partir de laboratorio/arquiteturas.json.
# Não edite à mão: mude o manifesto (ou os imports) e rode `python cinema.py gerar`.

# Imagens dos serviços de Event-Driven: um estágio por serviço, cada um com só o seu código.
#   docker build -f event_driven/Dockerfile --target <serviço> .     (o compose.yaml desta pasta faz isso)

FROM python:3.11-slim AS base
ENV PYTHONPATH=/exemplos:/exemplos/signal_driven:/exemplos/.gerado \
    PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /exemplos
# as bibliotecas da arquitetura (o Apache Airflow fica de fora: é muito pesado para o laboratório)
COPY event_driven/requirements.txt /tmp/req/event_driven/requirements.txt
RUN sed -i '/^apache-airflow/d' /tmp/req/event_driven/requirements.txt \
 && pip install --no-cache-dir -r /tmp/req/event_driven/requirements.txt
RUN pip install --no-cache-dir grpcio-tools
# os stubs gRPC, gerados dos .proto
COPY request_driven/proto/nosso_cinema.proto streaming/proto/streaming.proto /tmp/proto/
RUN mkdir -p .gerado && python -m grpc_tools.protoc -I/tmp/proto --python_out=.gerado --grpc_python_out=.gerado /tmp/proto/nosso_cinema.proto /tmp/proto/streaming.proto
# o núcleo comum a todos os serviços e o runtime do laboratório
COPY comum/ comum/
COPY nosso_cinema/ nosso_cinema/
COPY laboratorio/__init__.py laboratorio/servidor.py laboratorio/servico.py laboratorio/
COPY event_driven/__init__.py event_driven/
ENV ARQUITETURA=event_driven
EXPOSE 8000
CMD ["python", "-m", "laboratorio.servidor", "laboratorio.servico", "--porta", "8000"]

# bff: event_driven/bff
FROM base AS bff
COPY event_driven/bff/ event_driven/bff/
COPY docs/api/event_driven/bff.asyncapi.json docs/api/event_driven/bff.openapi.json docs/api/event_driven/
ENV SERVICO=bff PASTA=event_driven/bff

# compra-ingressos: event_driven/compra_ingressos + 2 arquivos que ele importa de fora
FROM base AS compra-ingressos
COPY event_driven/compra_ingressos/ event_driven/compra_ingressos/
COPY agentic/__init__.py agentic/_ausente.py agentic/
COPY docs/api/event_driven/compra-ingressos.asyncapi.json docs/api/event_driven/
ENV SERVICO=compra-ingressos PASTA=event_driven/compra_ingressos

# emissao-ingressos: event_driven/emissao_ingressos
FROM base AS emissao-ingressos
COPY event_driven/emissao_ingressos/ event_driven/emissao_ingressos/
COPY docs/api/event_driven/emissao-ingressos.asyncapi.json docs/api/event_driven/
ENV SERVICO=emissao-ingressos PASTA=event_driven/emissao_ingressos

# meus-ingressos-vas: event_driven/meus_ingressos_vas
FROM base AS meus-ingressos-vas
COPY event_driven/meus_ingressos_vas/ event_driven/meus_ingressos_vas/
COPY docs/api/event_driven/meus-ingressos-vas.asyncapi.json docs/api/event_driven/meus-ingressos-vas.openapi.json docs/api/event_driven/
ENV SERVICO=meus-ingressos-vas PASTA=event_driven/meus_ingressos_vas

# ocupacao-sessoes: event_driven/ocupacao_sessoes
FROM base AS ocupacao-sessoes
COPY event_driven/ocupacao_sessoes/ event_driven/ocupacao_sessoes/
COPY docs/api/event_driven/ocupacao-sessoes.asyncapi.json docs/api/event_driven/
ENV SERVICO=ocupacao-sessoes PASTA=event_driven/ocupacao_sessoes

# compositor-compras: event_driven/compositor_compras
FROM base AS compositor-compras
COPY event_driven/compositor_compras/ event_driven/compositor_compras/
COPY docs/api/event_driven/compositor-compras.asyncapi.json docs/api/event_driven/
ENV SERVICO=compositor-compras PASTA=event_driven/compositor_compras

# merge-vitrine: event_driven/merge_vitrine
FROM base AS merge-vitrine
COPY event_driven/merge_vitrine/ event_driven/merge_vitrine/
COPY docs/api/event_driven/merge-vitrine.asyncapi.json docs/api/event_driven/
ENV SERVICO=merge-vitrine PASTA=event_driven/merge_vitrine

# notificacao: event_driven/notificacao
FROM base AS notificacao
COPY event_driven/notificacao/ event_driven/notificacao/
COPY docs/api/event_driven/notificacao.asyncapi.json docs/api/event_driven/
ENV SERVICO=notificacao PASTA=event_driven/notificacao

# analytics: event_driven/analytics
FROM base AS analytics
COPY event_driven/analytics/ event_driven/analytics/
COPY docs/api/event_driven/analytics.asyncapi.json docs/api/event_driven/
ENV SERVICO=analytics PASTA=event_driven/analytics

# subscriber-emissao-ingressos: event_driven/subscriber_emissao_ingressos + 2 arquivos que ele importa de fora
FROM base AS subscriber-emissao-ingressos
COPY event_driven/subscriber_emissao_ingressos/ event_driven/subscriber_emissao_ingressos/
COPY request_driven/__init__.py request_driven/stubs.py request_driven/
COPY docs/api/event_driven/subscriber-emissao-ingressos.asyncapi.json docs/api/event_driven/
ENV SERVICO=subscriber-emissao-ingressos PASTA=event_driven/subscriber_emissao_ingressos

# re-executor-emissao: event_driven/re_executor_emissao + 2 arquivos que ele importa de fora
FROM base AS re-executor-emissao
COPY event_driven/re_executor_emissao/ event_driven/re_executor_emissao/
COPY request_driven/__init__.py request_driven/stubs.py request_driven/
COPY docs/api/event_driven/re-executor-emissao.asyncapi.json docs/api/event_driven/
ENV SERVICO=re-executor-emissao PASTA=event_driven/re_executor_emissao

# sink-de-ingressos: event_driven/sink_de_ingressos
FROM base AS sink-de-ingressos
COPY event_driven/sink_de_ingressos/ event_driven/sink_de_ingressos/
COPY docs/api/event_driven/sink-de-ingressos.asyncapi.json docs/api/event_driven/
ENV SERVICO=sink-de-ingressos PASTA=event_driven/sink_de_ingressos

# agente-atendimento: event_driven/agente_atendimento + 4 arquivos que ele importa de fora
FROM base AS agente-atendimento
COPY event_driven/agente_atendimento/ event_driven/agente_atendimento/
COPY agentic/__init__.py agentic/_ausente.py agentic/mensageria.py agentic/modelos.py agentic/
COPY docs/api/event_driven/agente-atendimento.asyncapi.json docs/api/event_driven/agente-atendimento.openapi.json docs/api/event_driven/
ENV SERVICO=agente-atendimento PASTA=event_driven/agente_atendimento

# agente-trocas: event_driven/agente_trocas + 3 arquivos que ele importa de fora
FROM base AS agente-trocas
COPY event_driven/agente_trocas/ event_driven/agente_trocas/
COPY agentic/__init__.py agentic/_ausente.py agentic/modelos.py agentic/
COPY docs/api/event_driven/agente-trocas.asyncapi.json docs/api/event_driven/
ENV SERVICO=agente-trocas PASTA=event_driven/agente_trocas

# servidor-a2a: event_driven/servidor_a2a + 3 arquivos que ele importa de fora
FROM base AS servidor-a2a
COPY event_driven/servidor_a2a/ event_driven/servidor_a2a/
COPY agentic/__init__.py agentic/
COPY agentic/protocolos/__init__.py agentic/protocolos/a2a_servidor.py agentic/protocolos/
COPY docs/api/event_driven/servidor-a2a.asyncapi.json docs/api/event_driven/
ENV SERVICO=servidor-a2a PASTA=event_driven/servidor_a2a

# servidor-mcp: event_driven/servidor_mcp
FROM base AS servidor-mcp
COPY event_driven/servidor_mcp/ event_driven/servidor_mcp/
COPY docs/api/event_driven/servidor-mcp.asyncapi.json docs/api/event_driven/servidor-mcp.openapi.json docs/api/event_driven/
ENV SERVICO=servidor-mcp PASTA=event_driven/servidor_mcp

# testes: o repositório inteiro, para verificar os exemplos e rodar os testes da arquitetura
FROM base AS testes
RUN pip install --no-cache-dir nats-py==2.9.0
COPY . .
CMD ["python", "-m", "laboratorio.testar"]
