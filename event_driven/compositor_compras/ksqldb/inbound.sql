-- o único inbound do compositor: os eventos das duas fontes, reparticionados pela compra, sem janela nem estado
CREATE STREAM compras_outbound    WITH (KAFKA_TOPIC='compra-ingressos.outbound',    VALUE_FORMAT='JSON_SR');
CREATE STREAM pagamentos_outbound WITH (KAFKA_TOPIC='carrinho-compras.outbound', VALUE_FORMAT='JSON_SR');

CREATE STREAM compositor_compras_inbound
  WITH (KAFKA_TOPIC='compositor-compras.inbound', VALUE_FORMAT='JSON_SR', PARTITIONS=6) AS
  SELECT * FROM compras_outbound PARTITION BY data->compraId;

INSERT INTO compositor_compras_inbound
  SELECT * FROM pagamentos_outbound PARTITION BY data->compraId;
