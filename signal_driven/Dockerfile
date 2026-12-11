# Gerado por laboratorio/gerar_compose.py a partir de laboratorio/arquiteturas.json.
# Não edite à mão: mude o manifesto (ou os imports) e rode `python cinema.py gerar`.

# Imagens dos serviços de Signal-Driven: um estágio por serviço, cada um com só o seu código.
#   docker build -f signal_driven/Dockerfile --target <serviço> .     (o compose.yaml desta pasta faz isso)

FROM python:3.11-slim AS base
ENV PYTHONPATH=/exemplos:/exemplos/signal_driven:/exemplos/.gerado \
    PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /exemplos
# as bibliotecas da arquitetura (o Apache Airflow fica de fora: é muito pesado para o laboratório)
COPY signal_driven/requirements.txt /tmp/req/signal_driven/requirements.txt
RUN sed -i '/^apache-airflow/d' /tmp/req/signal_driven/requirements.txt \
 && pip install --no-cache-dir -r /tmp/req/signal_driven/requirements.txt
# o núcleo comum a todos os serviços e o runtime do laboratório
COPY comum/ comum/
COPY nosso_cinema/ nosso_cinema/
COPY laboratorio/__init__.py laboratorio/servidor.py laboratorio/servico.py laboratorio/
COPY signal_driven/__init__.py signal_driven/
ENV ARQUITETURA=signal_driven
EXPOSE 8000
CMD ["python", "-m", "laboratorio.servidor", "laboratorio.servico", "--porta", "8000"]

# compra-ingressos: signal_driven/compra_ingressos + 10 arquivos que ele importa de fora
FROM base AS compra-ingressos
COPY signal_driven/compra_ingressos/ signal_driven/compra_ingressos/
COPY signal_driven/__init__.py signal_driven/
COPY signal_driven/signals/__init__.py signal_driven/signals/cell.py signal_driven/signals/cliente.py signal_driven/signals/kafka.py signal_driven/signals/nats.py signal_driven/signals/rabbit.py signal_driven/signals/signal.py signal_driven/signals/sns.py signal_driven/signals/sqs.py signal_driven/signals/
COPY docs/api/signal_driven/compra-ingressos.compra-ingressos.asyncapi.json docs/api/signal_driven/
ENV SERVICO=compra-ingressos PASTA=signal_driven/compra_ingressos

# carrinho-compras: signal_driven/carrinho_compras + 10 arquivos que ele importa de fora
FROM base AS carrinho-compras
COPY signal_driven/carrinho_compras/ signal_driven/carrinho_compras/
COPY signal_driven/__init__.py signal_driven/
COPY signal_driven/signals/__init__.py signal_driven/signals/cell.py signal_driven/signals/cliente.py signal_driven/signals/kafka.py signal_driven/signals/nats.py signal_driven/signals/rabbit.py signal_driven/signals/signal.py signal_driven/signals/sns.py signal_driven/signals/sqs.py signal_driven/signals/
COPY docs/api/signal_driven/carrinho-compras.carrinho-compras.asyncapi.json docs/api/signal_driven/
ENV SERVICO=carrinho-compras PASTA=signal_driven/carrinho_compras

# emissao-ingressos: signal_driven/emissao_ingressos + 10 arquivos que ele importa de fora
FROM base AS emissao-ingressos
COPY signal_driven/emissao_ingressos/ signal_driven/emissao_ingressos/
COPY signal_driven/__init__.py signal_driven/
COPY signal_driven/signals/__init__.py signal_driven/signals/cell.py signal_driven/signals/cliente.py signal_driven/signals/kafka.py signal_driven/signals/nats.py signal_driven/signals/rabbit.py signal_driven/signals/signal.py signal_driven/signals/sns.py signal_driven/signals/sqs.py signal_driven/signals/
COPY docs/api/signal_driven/emissao-ingressos.emissao-ingressos.asyncapi.json docs/api/signal_driven/
ENV SERVICO=emissao-ingressos PASTA=signal_driven/emissao_ingressos

# gestao-filmes: signal_driven/gestao_filmes + 10 arquivos que ele importa de fora
FROM base AS gestao-filmes
COPY signal_driven/gestao_filmes/ signal_driven/gestao_filmes/
COPY signal_driven/__init__.py signal_driven/
COPY signal_driven/signals/__init__.py signal_driven/signals/cell.py signal_driven/signals/cliente.py signal_driven/signals/kafka.py signal_driven/signals/nats.py signal_driven/signals/rabbit.py signal_driven/signals/signal.py signal_driven/signals/sns.py signal_driven/signals/sqs.py signal_driven/signals/
COPY docs/api/signal_driven/gestao-filmes.gestao-filmes.asyncapi.json docs/api/signal_driven/
ENV SERVICO=gestao-filmes PASTA=signal_driven/gestao_filmes

# meus-ingressos-vas: signal_driven/meus_ingressos_vas + 10 arquivos que ele importa de fora
FROM base AS meus-ingressos-vas
COPY signal_driven/meus_ingressos_vas/ signal_driven/meus_ingressos_vas/
COPY signal_driven/__init__.py signal_driven/
COPY signal_driven/signals/__init__.py signal_driven/signals/cell.py signal_driven/signals/cliente.py signal_driven/signals/kafka.py signal_driven/signals/nats.py signal_driven/signals/rabbit.py signal_driven/signals/signal.py signal_driven/signals/sns.py signal_driven/signals/sqs.py signal_driven/signals/
COPY docs/api/signal_driven/meus-ingressos-vas.consulta-compras.asyncapi.json docs/api/signal_driven/
ENV SERVICO=meus-ingressos-vas PASTA=signal_driven/meus_ingressos_vas

# meus-ingressos-mfe: signal_driven/meus_ingressos_mfe + 10 arquivos que ele importa de fora
FROM base AS meus-ingressos-mfe
COPY signal_driven/meus_ingressos_mfe/ signal_driven/meus_ingressos_mfe/
COPY signal_driven/__init__.py signal_driven/
COPY signal_driven/signals/__init__.py signal_driven/signals/cell.py signal_driven/signals/cliente.py signal_driven/signals/kafka.py signal_driven/signals/nats.py signal_driven/signals/rabbit.py signal_driven/signals/signal.py signal_driven/signals/sns.py signal_driven/signals/sqs.py signal_driven/signals/
COPY docs/api/signal_driven/meus-ingressos-mfe.meus-ingressos.asyncapi.json docs/api/signal_driven/
ENV SERVICO=meus-ingressos-mfe PASTA=signal_driven/meus_ingressos_mfe

# ocupacao-sessoes-vas: signal_driven/ocupacao_sessoes_vas + 10 arquivos que ele importa de fora
FROM base AS ocupacao-sessoes-vas
COPY signal_driven/ocupacao_sessoes_vas/ signal_driven/ocupacao_sessoes_vas/
COPY signal_driven/__init__.py signal_driven/
COPY signal_driven/signals/__init__.py signal_driven/signals/cell.py signal_driven/signals/cliente.py signal_driven/signals/kafka.py signal_driven/signals/nats.py signal_driven/signals/rabbit.py signal_driven/signals/signal.py signal_driven/signals/sns.py signal_driven/signals/sqs.py signal_driven/signals/
COPY docs/api/signal_driven/ocupacao-sessoes-vas.ocupacao-sessoes.asyncapi.json docs/api/signal_driven/
ENV SERVICO=ocupacao-sessoes-vas PASTA=signal_driven/ocupacao_sessoes_vas

# deteccao-fraudes-inf: signal_driven/deteccao_fraudes_inf + 10 arquivos que ele importa de fora
FROM base AS deteccao-fraudes-inf
COPY signal_driven/deteccao_fraudes_inf/ signal_driven/deteccao_fraudes_inf/
COPY signal_driven/__init__.py signal_driven/
COPY signal_driven/signals/__init__.py signal_driven/signals/cell.py signal_driven/signals/cliente.py signal_driven/signals/kafka.py signal_driven/signals/nats.py signal_driven/signals/rabbit.py signal_driven/signals/signal.py signal_driven/signals/sns.py signal_driven/signals/sqs.py signal_driven/signals/
COPY docs/api/signal_driven/deteccao-fraudes-inf.deteccao-fraudes.asyncapi.json docs/api/signal_driven/
ENV SERVICO=deteccao-fraudes-inf PASTA=signal_driven/deteccao_fraudes_inf

# atendimento-cliente-agt: signal_driven/atendimento_cliente_agt + 13 arquivos que ele importa de fora
FROM base AS atendimento-cliente-agt
COPY signal_driven/atendimento_cliente_agt/ signal_driven/atendimento_cliente_agt/
COPY signal_driven/__init__.py signal_driven/
COPY signal_driven/agentes/__init__.py signal_driven/agentes/ferramentas.py signal_driven/agentes/llm.py signal_driven/agentes/
COPY signal_driven/signals/__init__.py signal_driven/signals/cell.py signal_driven/signals/cliente.py signal_driven/signals/kafka.py signal_driven/signals/nats.py signal_driven/signals/rabbit.py signal_driven/signals/signal.py signal_driven/signals/sns.py signal_driven/signals/sqs.py signal_driven/signals/
COPY docs/api/signal_driven/atendimento-cliente-agt.atendimento-cliente.asyncapi.json docs/api/signal_driven/
ENV SERVICO=atendimento-cliente-agt PASTA=signal_driven/atendimento_cliente_agt

# recomendacao-filmes-agt: signal_driven/recomendacao_filmes_agt + 13 arquivos que ele importa de fora
FROM base AS recomendacao-filmes-agt
COPY signal_driven/recomendacao_filmes_agt/ signal_driven/recomendacao_filmes_agt/
COPY signal_driven/__init__.py signal_driven/
COPY signal_driven/agentes/__init__.py signal_driven/agentes/ferramentas.py signal_driven/agentes/llm.py signal_driven/agentes/
COPY signal_driven/signals/__init__.py signal_driven/signals/cell.py signal_driven/signals/cliente.py signal_driven/signals/kafka.py signal_driven/signals/nats.py signal_driven/signals/rabbit.py signal_driven/signals/signal.py signal_driven/signals/sns.py signal_driven/signals/sqs.py signal_driven/signals/
COPY docs/api/signal_driven/recomendacao-filmes-agt.recomendacao-filmes.asyncapi.json docs/api/signal_driven/
ENV SERVICO=recomendacao-filmes-agt PASTA=signal_driven/recomendacao_filmes_agt

# servidor-a2a: signal_driven/servidor_a2a + 13 arquivos que ele importa de fora
FROM base AS servidor-a2a
COPY signal_driven/servidor_a2a/ signal_driven/servidor_a2a/
COPY agentic/__init__.py agentic/
COPY agentic/protocolos/__init__.py agentic/protocolos/a2a_servidor.py agentic/protocolos/
COPY signal_driven/__init__.py signal_driven/
COPY signal_driven/signals/__init__.py signal_driven/signals/cell.py signal_driven/signals/cliente.py signal_driven/signals/kafka.py signal_driven/signals/nats.py signal_driven/signals/rabbit.py signal_driven/signals/signal.py signal_driven/signals/sns.py signal_driven/signals/sqs.py signal_driven/signals/
COPY docs/api/signal_driven/servidor-a2a.a2a-publico.asyncapi.json docs/api/signal_driven/
ENV SERVICO=servidor-a2a PASTA=signal_driven/servidor_a2a

# servidor-mcp: signal_driven/servidor_mcp + 10 arquivos que ele importa de fora
FROM base AS servidor-mcp
COPY signal_driven/servidor_mcp/ signal_driven/servidor_mcp/
COPY signal_driven/__init__.py signal_driven/
COPY signal_driven/signals/__init__.py signal_driven/signals/cell.py signal_driven/signals/cliente.py signal_driven/signals/kafka.py signal_driven/signals/nats.py signal_driven/signals/rabbit.py signal_driven/signals/signal.py signal_driven/signals/sns.py signal_driven/signals/sqs.py signal_driven/signals/
COPY docs/api/signal_driven/servidor-mcp.mcp-publico.asyncapi.json docs/api/signal_driven/
ENV SERVICO=servidor-mcp PASTA=signal_driven/servidor_mcp

# testes: o repositório inteiro, para verificar os exemplos e rodar os testes da arquitetura
FROM base AS testes
RUN pip install --no-cache-dir grpcio-tools
COPY . .
CMD ["python", "-m", "laboratorio.testar"]
