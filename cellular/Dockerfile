# Gerado por laboratorio/gerar_compose.py a partir de laboratorio/arquiteturas.json.
# Não edite à mão: mude o manifesto (ou os imports) e rode `python cinema.py gerar`.

# Imagens dos serviços de Cellular: um estágio por serviço, cada um com só o seu código.
#   docker build -f cellular/Dockerfile --target <serviço> .     (o compose.yaml desta pasta faz isso)

FROM python:3.11-slim AS base
ENV PYTHONPATH=/exemplos:/exemplos/signal_driven:/exemplos/.gerado \
    PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /exemplos
# as bibliotecas da arquitetura (o Apache Airflow fica de fora: é muito pesado para o laboratório)
COPY cellular/requirements.txt /tmp/req/cellular/requirements.txt
COPY signal_driven/requirements.txt /tmp/req/signal_driven/requirements.txt
RUN sed -i '/^apache-airflow/d' /tmp/req/cellular/requirements.txt \
 && pip install --no-cache-dir -r /tmp/req/cellular/requirements.txt
# o núcleo comum a todos os serviços e o runtime do laboratório
COPY comum/ comum/
COPY nosso_cinema/ nosso_cinema/
COPY laboratorio/__init__.py laboratorio/servidor.py laboratorio/servico.py laboratorio/
COPY cellular/__init__.py cellular/
ENV ARQUITETURA=cellular
EXPOSE 8000
CMD ["python", "-m", "laboratorio.servidor", "laboratorio.servico", "--porta", "8000"]

# celula-de-apresentacao: cellular/celula_de_apresentacao + 10 arquivos que ele importa de fora
FROM base AS celula-de-apresentacao
COPY cellular/celula_de_apresentacao/ cellular/celula_de_apresentacao/
COPY signal_driven/__init__.py signal_driven/
COPY signal_driven/signals/__init__.py signal_driven/signals/cell.py signal_driven/signals/cliente.py signal_driven/signals/kafka.py signal_driven/signals/nats.py signal_driven/signals/rabbit.py signal_driven/signals/signal.py signal_driven/signals/sns.py signal_driven/signals/sqs.py signal_driven/signals/
COPY docs/api/cellular/celula-de-apresentacao.asyncapi.json docs/api/cellular/celula-de-apresentacao.openapi.json docs/api/cellular/
ENV SERVICO=celula-de-apresentacao PASTA=cellular/celula_de_apresentacao

# celula-de-fachada: cellular/celula_de_fachada + 10 arquivos que ele importa de fora
FROM base AS celula-de-fachada
COPY cellular/celula_de_fachada/ cellular/celula_de_fachada/
COPY signal_driven/__init__.py signal_driven/
COPY signal_driven/signals/__init__.py signal_driven/signals/cell.py signal_driven/signals/cliente.py signal_driven/signals/kafka.py signal_driven/signals/nats.py signal_driven/signals/rabbit.py signal_driven/signals/signal.py signal_driven/signals/sns.py signal_driven/signals/sqs.py signal_driven/signals/
COPY docs/api/cellular/celula-de-fachada.asyncapi.json docs/api/cellular/celula-de-fachada.openapi.json docs/api/cellular/
ENV SERVICO=celula-de-fachada PASTA=cellular/celula_de_fachada

# celula-de-orquestracao: cellular/celula_de_orquestracao + 10 arquivos que ele importa de fora
FROM base AS celula-de-orquestracao
COPY cellular/celula_de_orquestracao/ cellular/celula_de_orquestracao/
COPY signal_driven/__init__.py signal_driven/
COPY signal_driven/signals/__init__.py signal_driven/signals/cell.py signal_driven/signals/cliente.py signal_driven/signals/kafka.py signal_driven/signals/nats.py signal_driven/signals/rabbit.py signal_driven/signals/signal.py signal_driven/signals/sns.py signal_driven/signals/sqs.py signal_driven/signals/
COPY docs/api/cellular/celula-de-orquestracao.asyncapi.json docs/api/cellular/celula-de-orquestracao.openapi.json docs/api/cellular/
ENV SERVICO=celula-de-orquestracao PASTA=cellular/celula_de_orquestracao

# celula-de-processamento: cellular/celula_de_processamento + 10 arquivos que ele importa de fora
FROM base AS celula-de-processamento
COPY cellular/celula_de_processamento/ cellular/celula_de_processamento/
COPY signal_driven/__init__.py signal_driven/
COPY signal_driven/signals/__init__.py signal_driven/signals/cell.py signal_driven/signals/cliente.py signal_driven/signals/kafka.py signal_driven/signals/nats.py signal_driven/signals/rabbit.py signal_driven/signals/signal.py signal_driven/signals/sns.py signal_driven/signals/sqs.py signal_driven/signals/
COPY docs/api/cellular/celula-de-processamento.asyncapi.json docs/api/cellular/celula-de-processamento.openapi.json docs/api/cellular/
ENV SERVICO=celula-de-processamento PASTA=cellular/celula_de_processamento

# celula-de-abstracao: cellular/celula_de_abstracao + 10 arquivos que ele importa de fora
FROM base AS celula-de-abstracao
COPY cellular/celula_de_abstracao/ cellular/celula_de_abstracao/
COPY signal_driven/__init__.py signal_driven/
COPY signal_driven/signals/__init__.py signal_driven/signals/cell.py signal_driven/signals/cliente.py signal_driven/signals/kafka.py signal_driven/signals/nats.py signal_driven/signals/rabbit.py signal_driven/signals/signal.py signal_driven/signals/sns.py signal_driven/signals/sqs.py signal_driven/signals/
COPY docs/api/cellular/celula-de-abstracao.asyncapi.json docs/api/cellular/celula-de-abstracao.openapi.json docs/api/cellular/
ENV SERVICO=celula-de-abstracao PASTA=cellular/celula_de_abstracao

# celula-de-consulta: cellular/celula_de_consulta
FROM base AS celula-de-consulta
COPY cellular/celula_de_consulta/ cellular/celula_de_consulta/
COPY docs/api/cellular/celula-de-consulta.asyncapi.json docs/api/cellular/celula-de-consulta.openapi.json docs/api/cellular/
ENV SERVICO=celula-de-consulta PASTA=cellular/celula_de_consulta

# celula-de-notificacao-ui: cellular/celula_de_notificacao_ui
FROM base AS celula-de-notificacao-ui
COPY cellular/celula_de_notificacao_ui/ cellular/celula_de_notificacao_ui/
COPY docs/api/cellular/celula-de-notificacao-ui.asyncapi.json docs/api/cellular/celula-de-notificacao-ui.openapi.json docs/api/cellular/
ENV SERVICO=celula-de-notificacao-ui PASTA=cellular/celula_de_notificacao_ui

# celula-de-notificacao-parceiros: cellular/celula_de_notificacao_parceiros
FROM base AS celula-de-notificacao-parceiros
COPY cellular/celula_de_notificacao_parceiros/ cellular/celula_de_notificacao_parceiros/
COPY docs/api/cellular/celula-de-notificacao-parceiros.asyncapi.json docs/api/cellular/celula-de-notificacao-parceiros.openapi.json docs/api/cellular/
ENV SERVICO=celula-de-notificacao-parceiros PASTA=cellular/celula_de_notificacao_parceiros

# generative-cell: cellular/generative_cell + 10 arquivos que ele importa de fora
FROM base AS generative-cell
COPY cellular/generative_cell/ cellular/generative_cell/
COPY signal_driven/__init__.py signal_driven/
COPY signal_driven/signals/__init__.py signal_driven/signals/cell.py signal_driven/signals/cliente.py signal_driven/signals/kafka.py signal_driven/signals/nats.py signal_driven/signals/rabbit.py signal_driven/signals/signal.py signal_driven/signals/sns.py signal_driven/signals/sqs.py signal_driven/signals/
COPY docs/api/cellular/generative-cell.asyncapi.json docs/api/cellular/generative-cell.openapi.json docs/api/cellular/
ENV SERVICO=generative-cell PASTA=cellular/generative_cell

# inference-cell: cellular/inference_cell + 10 arquivos que ele importa de fora
FROM base AS inference-cell
COPY cellular/inference_cell/ cellular/inference_cell/
COPY signal_driven/__init__.py signal_driven/
COPY signal_driven/signals/__init__.py signal_driven/signals/cell.py signal_driven/signals/cliente.py signal_driven/signals/kafka.py signal_driven/signals/nats.py signal_driven/signals/rabbit.py signal_driven/signals/signal.py signal_driven/signals/sns.py signal_driven/signals/sqs.py signal_driven/signals/
COPY docs/api/cellular/inference-cell.asyncapi.json docs/api/cellular/inference-cell.openapi.json docs/api/cellular/
ENV SERVICO=inference-cell PASTA=cellular/inference_cell

# knowledge-cell: cellular/knowledge_cell + 10 arquivos que ele importa de fora
FROM base AS knowledge-cell
COPY cellular/knowledge_cell/ cellular/knowledge_cell/
COPY signal_driven/__init__.py signal_driven/
COPY signal_driven/signals/__init__.py signal_driven/signals/cell.py signal_driven/signals/cliente.py signal_driven/signals/kafka.py signal_driven/signals/nats.py signal_driven/signals/rabbit.py signal_driven/signals/signal.py signal_driven/signals/sns.py signal_driven/signals/sqs.py signal_driven/signals/
COPY docs/api/cellular/knowledge-cell.asyncapi.json docs/api/cellular/knowledge-cell.openapi.json docs/api/cellular/
ENV SERVICO=knowledge-cell PASTA=cellular/knowledge_cell

# information-cell: cellular/information_cell
FROM base AS information-cell
COPY cellular/information_cell/ cellular/information_cell/
COPY docs/api/cellular/information-cell.asyncapi.json docs/api/cellular/
ENV SERVICO=information-cell PASTA=cellular/information_cell

# testes: o repositório inteiro, para verificar os exemplos e rodar os testes da arquitetura
FROM base AS testes
RUN pip install --no-cache-dir grpcio-tools
COPY . .
CMD ["python", "-m", "laboratorio.testar"]
