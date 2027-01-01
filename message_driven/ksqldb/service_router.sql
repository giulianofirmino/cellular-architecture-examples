CREATE STREAM service_outputs (correlationid VARCHAR KEY, kind VARCHAR, type VARCHAR, data VARCHAR)
  WITH (KAFKA_TOPIC = 'service.outbound', VALUE_FORMAT = 'JSON');

CREATE STREAM purchase_commands WITH (KAFKA_TOPIC = 'ticket-purchase.inbound') AS
  SELECT * FROM service_outputs WHERE kind = 'command' AND type = 'ExchangeShowtime';
