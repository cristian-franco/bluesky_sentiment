"""
Bluesky firehose consumer.

Subscribes to the AT Protocol firehose WebSocket, extracts post records,
and forwards them to a Kafka topic.
"""

import json
from websockets.sync.client import connect
import logging
import os
import sys

from producer import KafkaPostProducer

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
log = logging.getLogger(__name__)

KAFKA_BOOTSTRAP_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
KAFKA_TOPIC = os.getenv("KAFKA_TOPIC", "bluesky-posts")

URI = "wss://jetstream1.us-west.bsky.network/subscribe?wantedCollections=app.bsky.feed.post"

def stream_posts(producer: KafkaPostProducer) -> None:
    with connect(URI) as ws:
        for raw_message in ws:
            event = json.loads(raw_message)

            if event.get("kind") != "commit":
                continue

            commit = event.get("commit", {})
            if (
                commit.get("operation") == "create"
                and commit.get("collection") == "app.bsky.feed.post"
            ):
                record = commit.get("record", {})
                if record.get("langs") == ["en"]:
                    did = event.get("did")
                    rkey = commit.get("rkey")
                    post = {
                        "did": did,
                        "rkey": rkey,
                        "url": f"https://bsky.app/profile/{did}/post/{rkey}",
                        "text": record.get("text", ""),
                        "createdAt": record.get("createdAt", ""),
                        "langs": record.get("langs", []),
                    }
                    producer.send(post)




def run():
    producer = KafkaPostProducer(KAFKA_BOOTSTRAP_SERVERS, KAFKA_TOPIC)
    log.info("Starting Bluesky firehose consumer → Kafka topic '%s'", KAFKA_TOPIC)
    try:
        stream_posts(producer)
    except KeyboardInterrupt:
        log.info("Interrupted — shutting down")
    except Exception as e:
        log.error("Jetstream error: %s", e)
        raise
    finally:
        producer.close()


if __name__ == "__main__":
    run()
