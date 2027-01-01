import os

import boto3

from signals.signal import Signal, para_json


class SnsBus:
    def __init__(self, ingress: dict):
        self.topic = ingress["topic_arn"]
        self.sns = boto3.client("sns", endpoint_url=os.getenv("AWS_ENDPOINT_URL"),
                                region_name=os.getenv("AWS_DEFAULT_REGION", "us-east-1"))

    def publish(self, envelope: Signal) -> None:
        self.sns.publish(TopicArn=self.topic, Message=para_json(envelope),
                         MessageAttributes={"type": {"DataType": "String", "StringValue": envelope.type}})
