-- Merge: as duas fontes em um único inbound, reparticionadas pela compra, para um único escritor
CREATE STREAM compras_outbound WITH (KAFKA_TOPIC='compra-ingressos.outbound',          VALUE_FORMAT='JSON_SR');
CREATE STREAM emissao_outbound WITH (KAFKA_TOPIC='emissao-ingressos.outbound', VALUE_FORMAT='JSON_SR');

CREATE STREAM visao_ingressos_inbound
  WITH (KAFKA_TOPIC='visao-ingressos.inbound', VALUE_FORMAT='JSON_SR', PARTITIONS=6) AS
  SELECT * FROM compras_outbound PARTITION BY data->compraId;

INSERT INTO visao_ingressos_inbound
  SELECT * FROM emissao_outbound PARTITION BY data->compraId;
