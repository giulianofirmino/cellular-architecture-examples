-- Router: os comandos que o agente publica, sem destino, seguem para quem os executa
CREATE STREAM saidas_atendimento (correlationid VARCHAR KEY, kind VARCHAR, type VARCHAR, data VARCHAR)
  WITH (KAFKA_TOPIC = 'atendimento.outbound', VALUE_FORMAT = 'JSON');

CREATE STREAM comandos_compra WITH (KAFKA_TOPIC = 'compra-ingressos.inbound') AS
  SELECT * FROM saidas_atendimento WHERE kind = 'command' AND type = 'TrocarSessao';
