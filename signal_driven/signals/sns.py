"""Barramento sobre um tópico do Amazon SNS."""
import os

import boto3

from signals.signal import Signal, para_json


class SnsBus:
    def __init__(self, ingress: dict):
        self.topico = ingress["topic_arn"]                              # tópico único, informado pelo registry
        self.sns = boto3.client("sns", endpoint_url=os.getenv("AWS_ENDPOINT_URL"),
                                region_name=os.getenv("AWS_DEFAULT_REGION", "us-east-1"))

    def publish(self, envelope: Signal) -> None:
        # o tipo vai como atributo: as assinaturas dos Subscribers filtram por ele no próprio SNS
        self.sns.publish(TopicArn=self.topico, Message=para_json(envelope),
                         MessageAttributes={"type": {"DataType": "String", "StringValue": envelope.type}})
