.PHONY: run-bluesky-consumer install

run-bluesky-consumer:
	docker-compose up kafka-init kafka kafka-ui -d
	uv run --package bluesky-consumer python bluesky-consumer/main.py

install:
	uv sync
