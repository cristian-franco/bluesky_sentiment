"""Kafka producer wrapper for Bluesky posts."""

import json
import logging

from kafka import KafkaProducer
from kafka.errors import KafkaError

log = logging.getLogger(__name__)


class KafkaPostProducer:
    def __init__(self, bootstrap_servers: str, topic: str):
        self.topic = topic
        self._producer = KafkaProducer(
            bootstrap_servers=bootstrap_servers,
            value_serializer=lambda v: json.dumps(v).encode("utf-8"),
            compression_type="gzip",
            # Deliver at least once; idempotent would need acks='all'
            acks=1,
            retries=3,
        )
        self._count = 0

    def send(self, post: dict):
        future = self._producer.send(self.topic, value=post)
        future.add_errback(self._on_error)
        self._count += 1
        if self._count % 1000 == 0:
            log.info("Sent %d posts to Kafka", self._count)
            self._producer.flush()

    def close(self):
        self._producer.flush()
        self._producer.close()
        log.info("Kafka producer closed after %d posts", self._count)

    @staticmethod
    def _on_error(exc: KafkaError):
        log.error("Kafka send error: %s", exc)
