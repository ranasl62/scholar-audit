from datetime import datetime, timezone

from app.clients.http import (
    MAX_RETRY_WAIT_SECONDS,
    parse_retry_after,
    retry_wait_seconds,
    should_fail_fast,
)


def test_numeric_retry_after_is_parsed():
    assert parse_retry_after("21274") == 21274.0
    assert parse_retry_after("1.5") == 1.5


def test_http_date_retry_after_is_parsed():
    now = datetime(2027, 1, 1, 18, 0, tzinfo=timezone.utc)
    assert parse_retry_after("Fri, 01 Jan 2027 18:00:08 GMT", now=now) == 8.0


def test_retry_wait_is_capped():
    assert retry_wait_seconds(21274, 0.6) == MAX_RETRY_WAIT_SECONDS
    assert retry_wait_seconds(None, 0.6) == 0.6
    assert retry_wait_seconds(1, 0.6) == 1


def test_long_rate_limit_fails_fast():
    assert should_fail_fast(429, 21274)
    assert not should_fail_fast(429, 1)
    assert not should_fail_fast(503, 21274)
