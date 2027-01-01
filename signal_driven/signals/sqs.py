import logging
import os
import time

import boto3

from signals.signal import de_json

log = logging.getLogger("signals.sqs")


class SqsInbox:
    def __init__(self, binding: dict):
        self.queue = binding["queue_url"]
        self.sqs = boto3.client("sqs", endpoint_url=os.getenv("AWS_ENDPOINT_URL"),
                                region_name=os.getenv("AWS_DEFAULT_REGION", "us-east-1"))

    def receive(self, deliver, active) -> None:
        while True:
            try:
                messages = self.sqs.receive_message(QueueUrl=self.queue, WaitTimeSeconds=10,
                                                     MaxNumberOfMessages=10).get("Messages", [])
                active()
                for m in messages:
                    deliver(de_json(m["Body"]))
                    self.sqs.delete_message(QueueUrl=self.queue, ReceiptHandle=m["ReceiptHandle"])
            except Exception as exc:
                log.warning("Inbox error: %s", exc)
                time.sleep(3)
