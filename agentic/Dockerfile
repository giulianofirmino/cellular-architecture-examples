# Gerado por laboratorio/gerar_compose.py a partir de laboratorio/arquiteturas.json.
# Não edite à mão: mude o manifesto (ou os imports) e rode `python cinema.py gerar`.

# Imagens dos serviços de Agentic: um estágio por serviço, cada um com só o seu código.
#   docker build -f agentic/Dockerfile --target <serviço> .     (o compose.yaml desta pasta faz isso)

FROM python:3.11-slim AS base
ENV PYTHONPATH=/exemplos:/exemplos/signal_driven:/exemplos/.gerado \
    PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /exemplos
# as bibliotecas da arquitetura (o Apache Airflow fica de fora: é muito pesado para o laboratório)
COPY agentic/requirements.txt /tmp/req/agentic/requirements.txt
RUN sed -i '/^apache-airflow/d' /tmp/req/agentic/requirements.txt \
 && pip install --no-cache-dir -r /tmp/req/agentic/requirements.txt
# o núcleo comum a todos os serviços e o runtime do laboratório
COPY comum/ comum/
COPY nosso_cinema/ nosso_cinema/
COPY laboratorio/__init__.py laboratorio/servidor.py laboratorio/servico.py laboratorio/
COPY agentic/__init__.py agentic/
ENV ARQUITETURA=agentic
EXPOSE 8000
CMD ["python", "-m", "laboratorio.servidor", "laboratorio.servico", "--porta", "8000"]

# single: agentic/single + 3 arquivos que ele importa de fora
FROM base AS single
COPY agentic/single/ agentic/single/
COPY agentic/__init__.py agentic/_ausente.py agentic/modelos.py agentic/
COPY docs/api/agentic/single.asyncapi.json docs/api/agentic/
ENV SERVICO=single PASTA=agentic/single

# multi: agentic/multi + 6 arquivos que ele importa de fora
FROM base AS multi
COPY agentic/multi/ agentic/multi/
COPY agentic/__init__.py agentic/_ausente.py agentic/modelos.py agentic/
COPY agentic/single/__init__.py agentic/single/conversa.py agentic/single/tarefas.py agentic/single/
COPY docs/api/agentic/multi.openapi.json docs/api/agentic/
ENV SERVICO=multi PASTA=agentic/multi

# protocolos: agentic/protocolos + 3 arquivos que ele importa de fora
FROM base AS protocolos
COPY agentic/protocolos/ agentic/protocolos/
COPY agentic/__init__.py agentic/_ausente.py agentic/modelos.py agentic/
COPY docs/api/agentic/protocolos.openapi.json docs/api/agentic/
ENV SERVICO=protocolos PASTA=agentic/protocolos

# testes: o repositório inteiro, para verificar os exemplos e rodar os testes da arquitetura
FROM base AS testes
RUN pip install --no-cache-dir grpcio-tools
RUN pip install --no-cache-dir nats-py==2.9.0
COPY . .
CMD ["python", "-m", "laboratorio.testar"]
