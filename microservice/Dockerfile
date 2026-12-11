# Gerado por laboratorio/gerar_compose.py a partir de laboratorio/arquiteturas.json.
# Não edite à mão: mude o manifesto (ou os imports) e rode `python cinema.py gerar`.

# Imagens dos serviços de Microservice: um estágio por serviço, cada um com só o seu código.
#   docker build -f microservice/Dockerfile --target <serviço> .     (o compose.yaml desta pasta faz isso)

FROM python:3.11-slim AS base
ENV PYTHONPATH=/exemplos:/exemplos/signal_driven:/exemplos/.gerado \
    PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /exemplos
# as bibliotecas da arquitetura (o Apache Airflow fica de fora: é muito pesado para o laboratório)
COPY microservice/requirements.txt /tmp/req/microservice/requirements.txt
RUN sed -i '/^apache-airflow/d' /tmp/req/microservice/requirements.txt \
 && pip install --no-cache-dir -r /tmp/req/microservice/requirements.txt
# o núcleo comum a todos os serviços e o runtime do laboratório
COPY comum/ comum/
COPY nosso_cinema/ nosso_cinema/
COPY laboratorio/__init__.py laboratorio/servidor.py laboratorio/servico.py laboratorio/
COPY microservice/__init__.py microservice/
ENV ARQUITETURA=microservice
EXPOSE 8000
CMD ["python", "-m", "laboratorio.servidor", "laboratorio.servico", "--porta", "8000"]

# compra-ingressos: microservice/compra_ingressos
FROM base AS compra-ingressos
COPY microservice/compra_ingressos/ microservice/compra_ingressos/
ENV SERVICO=compra-ingressos PASTA=microservice/compra_ingressos

# gestao-filmes: microservice/gestao_filmes
FROM base AS gestao-filmes
COPY microservice/gestao_filmes/ microservice/gestao_filmes/
COPY docs/api/microservice/gestao-filmes.openapi.json docs/api/microservice/
ENV SERVICO=gestao-filmes PASTA=microservice/gestao_filmes

# testes: o repositório inteiro, para verificar os exemplos e rodar os testes da arquitetura
FROM base AS testes
RUN pip install --no-cache-dir grpcio-tools
RUN pip install --no-cache-dir nats-py==2.9.0
COPY . .
CMD ["python", "-m", "laboratorio.testar"]
