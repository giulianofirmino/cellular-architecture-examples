CREATE STREAM purchases_outbound WITH (KAFKA_TOPIC='ticket-purchase.outbound',          VALUE_FORMAT='JSON_SR');
CREATE STREAM issuance_outbound WITH (KAFKA_TOPIC='ticket-issuance.outbound', VALUE_FORMAT='JSON_SR');

CREATE STREAM ticket_view_inbound
  WITH (KAFKA_TOPIC='ticket-view.inbound', VALUE_FORMAT='JSON_SR', PARTITIONS=6) AS
  SELECT * FROM purchases_outbound PARTITION BY data->purchaseId;

INSERT INTO ticket_view_inbound
  SELECT * FROM issuance_outbound PARTITION BY data->purchaseId;
