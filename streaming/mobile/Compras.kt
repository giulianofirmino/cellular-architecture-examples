// [livro:st_mqtt_mobile]
// no aplicativo: sessão persistente, para receber o que chegou enquanto a rede caiu
val cliente = MqttClient.builder().useMqttVersion5()
    .identifier("app-$clienteId").serverHost("mqtt.nossocinema.com.br").serverPort(8883).sslWithDefaultConfig()
    .automaticReconnectWithDefaultConfig()
    .buildAsync()

cliente.connectWith().cleanStart(false).sessionExpiryInterval(3600).send().thenCompose {
    cliente.subscribeWith().topicFilter("clientes/$clienteId/compras/+").qos(MqttQos.AT_LEAST_ONCE)
        .callback { mensagem -> atualizarCompra(String(mensagem.payloadAsBytes)) }
        .send()
}
// [/livro:st_mqtt_mobile]
