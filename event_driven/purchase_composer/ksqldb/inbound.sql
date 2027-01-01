CREATE STREAM purchases_outbound    WITH (KAFKA_TOPIC='ticket-purchase.outbound',    VALUE_FORMAT='JSON_SR');
CREATE STREAM payments_outbound WITH (KAFKA_TOPIC='shopping-cart.outbound', VALUE_FORMAT='JSON_SR');

CREATE STREAM purchase_composer_inbound
  WITH (KAFKA_TOPIC='purchase-composer.inbound', VALUE_FORMAT='JSON_SR', PARTITIONS=6) AS
  SELECT * FROM purchases_outbound PARTITION BY data->purchaseId;

INSERT INTO purchase_composer_inbound
  SELECT * FROM payments_outbound PARTITION BY data->purchaseId;
