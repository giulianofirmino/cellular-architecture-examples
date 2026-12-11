# Gerado por laboratorio/gerar_compose.py a partir de laboratorio/arquiteturas.json.
# Não edite à mão: mude o manifesto (ou os imports) e rode `python cinema.py gerar`.

# Imagens dos serviços de Message-Driven: um estágio por serviço, cada um com só o seu código.
#   docker build -f message_driven/Dockerfile --target <serviço> .     (o compose.yaml desta pasta faz isso)

FROM python:3.11-slim AS base
ENV PYTHONPATH=/exemplos:/exemplos/signal_driven:/exemplos/.gerado \
    PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /exemplos
# as bibliotecas da arquitetura (o Apache Airflow fica de fora: é muito pesado para o laboratório)
COPY message_driven/requirements.txt /tmp/req/message_driven/requirements.txt
RUN sed -i '/^apache-airflow/d' /tmp/req/message_driven/requirements.txt \
 && pip install --no-cache-dir -r /tmp/req/message_driven/requirements.txt
# o núcleo comum a todos os serviços e o runtime do laboratório
COPY comum/ comum/
COPY nosso_cinema/ nosso_cinema/
COPY laboratorio/__init__.py laboratorio/servidor.py laboratorio/servico.py laboratorio/
COPY message_driven/__init__.py message_driven/
ENV ARQUITETURA=message_driven
EXPOSE 8000
CMD ["python", "-m", "laboratorio.servidor", "laboratorio.servico", "--porta", "8000"]

# compra-ingressos: message_driven/compra_ingressos
FROM base AS compra-ingressos
COPY message_driven/compra_ingressos/ message_driven/compra_ingressos/
COPY docs/api/message_driven/compra-ingressos.asyncapi.json docs/api/message_driven/
ENV SERVICO=compra-ingressos PASTA=message_driven/compra_ingressos

# emissao-ingressos: message_driven/emissao_ingressos
FROM base AS emissao-ingressos
COPY message_driven/emissao_ingressos/ message_driven/emissao_ingressos/
COPY docs/api/message_driven/emissao-ingressos.asyncapi.json docs/api/message_driven/
ENV SERVICO=emissao-ingressos PASTA=message_driven/emissao_ingressos

# router-compras: message_driven/router_compras
FROM base AS router-compras
COPY message_driven/router_compras/ message_driven/router_compras/
COPY docs/api/message_driven/router-compras.asyncapi.json docs/api/message_driven/
ENV SERVICO=router-compras PASTA=message_driven/router_compras

# splitter-itens: message_driven/splitter_itens
FROM base AS splitter-itens
COPY message_driven/splitter_itens/ message_driven/splitter_itens/
COPY docs/api/message_driven/splitter-itens.asyncapi.json docs/api/message_driven/
ENV SERVICO=splitter-itens PASTA=message_driven/splitter_itens

# enricher-compras: message_driven/enricher_compras
FROM base AS enricher-compras
COPY message_driven/enricher_compras/ message_driven/enricher_compras/
COPY docs/api/message_driven/enricher-compras.asyncapi.json docs/api/message_driven/
ENV SERVICO=enricher-compras PASTA=message_driven/enricher_compras

# filter-compras-aprovadas: message_driven/filter_compras_aprovadas
FROM base AS filter-compras-aprovadas
COPY message_driven/filter_compras_aprovadas/ message_driven/filter_compras_aprovadas/
COPY docs/api/message_driven/filter-compras-aprovadas.asyncapi.json docs/api/message_driven/
ENV SERVICO=filter-compras-aprovadas PASTA=message_driven/filter_compras_aprovadas

# translator-cobranca: message_driven/translator_cobranca
FROM base AS translator-cobranca
COPY message_driven/translator_cobranca/ message_driven/translator_cobranca/
COPY docs/api/message_driven/translator-cobranca.asyncapi.json docs/api/message_driven/
ENV SERVICO=translator-cobranca PASTA=message_driven/translator_cobranca

# crew-lancamento: message_driven/crew_lancamento + 5 arquivos que ele importa de fora
FROM base AS crew-lancamento
COPY message_driven/crew_lancamento/ message_driven/crew_lancamento/
COPY agentic/__init__.py agentic/_ausente.py agentic/modelos.py agentic/
COPY agentic/multi/__init__.py agentic/multi/crew.py agentic/multi/
COPY docs/api/message_driven/crew-lancamento.asyncapi.json docs/api/message_driven/
ENV SERVICO=crew-lancamento PASTA=message_driven/crew_lancamento

# agente-atendimento: message_driven/agente_atendimento + 4 arquivos que ele importa de fora
FROM base AS agente-atendimento
COPY message_driven/agente_atendimento/ message_driven/agente_atendimento/
COPY agentic/__init__.py agentic/_ausente.py agentic/mensageria.py agentic/modelos.py agentic/
COPY docs/api/message_driven/agente-atendimento.asyncapi.json docs/api/message_driven/
ENV SERVICO=agente-atendimento PASTA=message_driven/agente_atendimento

# servidor-a2a: message_driven/servidor_a2a + 3 arquivos que ele importa de fora
FROM base AS servidor-a2a
COPY message_driven/servidor_a2a/ message_driven/servidor_a2a/
COPY agentic/__init__.py agentic/
COPY agentic/protocolos/__init__.py agentic/protocolos/a2a_servidor.py agentic/protocolos/
COPY docs/api/message_driven/servidor-a2a.asyncapi.json docs/api/message_driven/
ENV SERVICO=servidor-a2a PASTA=message_driven/servidor_a2a

# servidor-mcp: message_driven/servidor_mcp
FROM base AS servidor-mcp
COPY message_driven/servidor_mcp/ message_driven/servidor_mcp/
COPY docs/api/message_driven/servidor-mcp.asyncapi.json docs/api/message_driven/
ENV SERVICO=servidor-mcp PASTA=message_driven/servidor_mcp

# testes: o repositório inteiro, para verificar os exemplos e rodar os testes da arquitetura
FROM base AS testes
RUN pip install --no-cache-dir grpcio-tools
RUN pip install --no-cache-dir nats-py==2.9.0
COPY . .
CMD ["python", "-m", "laboratorio.testar"]
