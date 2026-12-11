"""Caixa de entrada sobre uma fila do Amazon SQS."""
import logging
import os
import time

import boto3

from signals.signal import de_json

log = logging.getLogger("signals.sqs")


class SqsInbox:
    def __init__(self, binding: dict):
        self.fila = binding["queue_url"]                                # fila exclusiva da aplicação
        self.sqs = boto3.client("sqs", endpoint_url=os.getenv("AWS_ENDPOINT_URL"),
                                region_name=os.getenv("AWS_DEFAULT_REGION", "us-east-1"))

    def receive(self, entregar, ativo) -> None:
        while True:
            try:
                mensagens = self.sqs.receive_message(QueueUrl=self.fila, WaitTimeSeconds=10,
                                                     MaxNumberOfMessages=10).get("Messages", [])
                ativo()
                for m in mensagens:
                    entregar(de_json(m["Body"]))
                    self.sqs.delete_message(QueueUrl=self.fila, ReceiptHandle=m["ReceiptHandle"])  # confirma depois de tratar
            except Exception as exc:                                    # não apagada: volta após o visibility timeout
                log.warning("Erro na caixa de entrada: %s", exc)
                time.sleep(3)
