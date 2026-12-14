import unittest
from unittest.mock import patch

import collect_recent_inputs as collector
from collect_recent_inputs import requests


def failure(code, hint=None):
    response = requests.Response()
    response.status_code = code
    if hint:
        response.headers["Retry-After"] = hint
    return requests.HTTPError(response=response)


class RetryTests(unittest.TestCase):
    def setUp(self):
        self.get = self.enterContext(patch.object(requests, "get"))
        self.sleep = self.enterContext(patch.object(collector.time, "sleep"))

    def fetch(self):
        return collector.request_source("https://example.invalid", {"test": 1})

    def test_rate_limit(self):
        ok = requests.Response()
        ok.status_code = 200
        self.get.side_effect = [failure(429, "90"), ok]
        self.assertIs(self.fetch(), ok)
        self.sleep.assert_called_once_with(90)

    def test_date(self):
        from datetime import UTC, datetime
        with patch.object(collector, "datetime") as clock:
            clock.now.return_value = datetime(2026, 12, 15, tzinfo=UTC)
            self.assertEqual(collector.retry_after_seconds("Tue, 15 Dec 2026 00:02:00 GMT"), 120)

    def test_budget(self):
        self.get.side_effect = [failure(429, "180"), failure(429, "90")]
        with self.assertRaises(requests.HTTPError):
            self.fetch()
        self.sleep.assert_called_once_with(180)

    def test_exhaustion(self):
        self.get.side_effect = failure(429, "bad")
        with self.assertRaises(requests.HTTPError):
            self.fetch()
        self.assertEqual(self.get.call_count, 3)
        self.assertEqual([c.args[0] for c in self.sleep.call_args_list], [60, 120])

    def test_permanent(self):
        for err in (failure(400), requests.exceptions.SSLError()):
            self.get.side_effect = err
            with self.assertRaises(type(err)):
                self.fetch()
        self.sleep.assert_not_called()

    def test_transient(self):
        ok = requests.Response()
        ok.status_code = 200
        self.get.side_effect = [requests.Timeout(), failure(503), ok]
        self.assertIs(self.fetch(), ok)
        self.assertEqual(self.sleep.call_count, 2)
