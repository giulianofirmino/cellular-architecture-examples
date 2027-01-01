// [book:st_mqtt_mobile]
val customer = MqttClient.builder().useMqttVersion5()
    .identifier("app-$customerId").serverHost("mqtt.ourcinema.com.br").serverPort(8883).sslWithDefaultConfig()
    .automaticReconnectWithDefaultConfig()
    .buildAsync()

customer.connectWith().cleanStart(false).sessionExpiryInterval(3600).send().thenCompose {
    customer.subscribeWith().topicFilter("customers/$customerId/purchases/+").qos(MqttQos.AT_LEAST_ONCE)
        .callback { message -> updatePurchase(String(message.payloadAsBytes)) }
        .send()
}
// [/book:st_mqtt_mobile]
