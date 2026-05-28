"""Tests for extract_post in main.py."""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from unittest.mock import MagicMock
from main import extract_post


def make_commit(ops):
    commit = MagicMock()
    commit.repo = "did:plc:abc123"
    commit.ops = ops
    return commit


def make_op(py_type="app.bsky.feed.post", text="Hello world", langs=None, tags=None, reply=None, action="create", cid="cid123"):
    op = MagicMock()
    op.action = action
    op.cid = cid
    op.record.py_type = py_type
    op.record.text = text
    op.record.langs = langs or []
    op.record.tags = tags or []
    op.record.reply = reply
    op.record.created_at = "2026-05-28T00:00:00Z"
    return op


class TestExtractPost:
    def test_valid_post_returns_dict(self):
        op = make_op(text="Hello world")
        result = extract_post(make_commit([op]))

        assert result is not None
        assert result["text"] == "Hello world"
        assert result["did"] == "did:plc:abc123"
        assert result["cid"] == "cid123"

    def test_non_post_record_returns_none(self):
        op = make_op(py_type="app.bsky.actor.profile")
        assert extract_post(make_commit([op])) is None

    def test_empty_text_returns_none(self):
        op = make_op(text="   ")
        assert extract_post(make_commit([op])) is None

    def test_blank_text_returns_none(self):
        op = make_op(text="")
        assert extract_post(make_commit([op])) is None

    def test_non_create_action_returns_none(self):
        op = make_op(action="delete")
        assert extract_post(make_commit([op])) is None

    def test_missing_cid_returns_none(self):
        op = make_op(cid=None)
        assert extract_post(make_commit([op])) is None

    def test_no_ops_returns_none(self):
        assert extract_post(make_commit([])) is None

    def test_reply_flag_set(self):
        reply = MagicMock()
        op = make_op(reply=reply)
        result = extract_post(make_commit([op]))
        assert result["is_reply"] is True

    def test_non_reply_flag_unset(self):
        op = make_op(reply=None)
        result = extract_post(make_commit([op]))
        assert result["is_reply"] is False

    def test_langs_and_tags_preserved(self):
        op = make_op(langs=["en", "es"], tags=["news", "tech"])
        result = extract_post(make_commit([op]))
        assert result["langs"] == ["en", "es"]
        assert result["tags"] == ["news", "tech"]

    def test_created_at_from_record(self):
        op = make_op()
        result = extract_post(make_commit([op]))
        assert result["created_at"] == "2026-05-28T00:00:00Z"

    def test_missing_created_at_falls_back_to_now(self):
        op = make_op()
        op.record.created_at = None
        result = extract_post(make_commit([op]))
        assert result["created_at"] is not None
        assert "T" in result["created_at"]  # ISO format

    def test_ingested_at_always_present(self):
        op = make_op()
        result = extract_post(make_commit([op]))
        assert "ingested_at" in result
        assert result["ingested_at"] is not None

    def test_first_matching_op_returned(self):
        non_post = make_op(py_type="app.bsky.actor.profile")
        post = make_op(text="Second op is a post", cid="cid456")
        result = extract_post(make_commit([non_post, post]))
        assert result is not None
        assert result["text"] == "Second op is a post"
