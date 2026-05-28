"""Tests for KafkaPostProducer."""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from unittest.mock import MagicMock, patch, call
from producer import KafkaPostProducer


def make_producer():
    with patch("producer.KafkaProducer") as mock_cls:
        mock_instance = MagicMock()
        mock_cls.return_value = mock_instance
        producer = KafkaPostProducer("localhost:9092", "test-topic")
        return producer, mock_instance


class TestKafkaPostProducer:
    def test_send_calls_kafka_producer(self):
        producer, mock_kafka = make_producer()
        post = {"text": "hello", "did": "did:plc:abc"}

        producer.send(post)

        mock_kafka.send.assert_called_once_with("test-topic", value=post)

    def test_send_increments_count(self):
        producer, _ = make_producer()
        assert producer._count == 0
        producer.send({"text": "a"})
        assert producer._count == 1
        producer.send({"text": "b"})
        assert producer._count == 2

    def test_flush_called_at_1000_messages(self):
        producer, mock_kafka = make_producer()
        for i in range(1000):
            producer.send({"text": str(i)})
        mock_kafka.flush.assert_called_once()

    def test_flush_not_called_before_1000(self):
        producer, mock_kafka = make_producer()
        for i in range(999):
            producer.send({"text": str(i)})
        mock_kafka.flush.assert_not_called()

    def test_close_flushes_and_closes(self):
        producer, mock_kafka = make_producer()
        producer.send({"text": "hello"})
        producer.close()

        mock_kafka.flush.assert_called()
        mock_kafka.close.assert_called_once()

    def test_errback_registered_on_send(self):
        producer, mock_kafka = make_producer()
        mock_future = MagicMock()
        mock_kafka.send.return_value = mock_future

        producer.send({"text": "hello"})

        mock_future.add_errback.assert_called_once_with(producer._on_error)

    def test_on_error_logs_error(self):
        with patch("producer.log") as mock_log:
            KafkaPostProducer._on_error(Exception("broker unavailable"))
            mock_log.error.assert_called_once()
