"""Offline regression tests for archive verification, with no publication calls."""
import unittest
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError, URLError
from urllib.request import Request

import public_download


BASE = 'https://example.org/library/'
REQ = Request(BASE + 'qa/episode.json')


def http_error(status, headers=None):
    return HTTPError(REQ.full_url, status, 'test', headers or {}, None)


def reply(url=REQ.full_url):
    response = MagicMock()
    response.__enter__.return_value = response
    response.status = 200
    response.geturl.return_value = url
    response.read.return_value = b'checked bytes'
    response.headers.get_content_type.return_value = 'application/json'
    return response


@patch('public_download.time.sleep')
@patch('public_download.urlopen')
class ArchiveDownloadTests(unittest.TestCase):
    def test_transient_503_then_timeout_then_success(self, fetch, sleep):
        fetch.side_effect = [http_error(503), URLError(TimeoutError()), reply()]
        self.assertEqual(public_download.download(REQ, BASE),
                         (b'checked bytes', 'application/json'))
        self.assertEqual([x.args[0] for x in sleep.call_args_list], [2, 5])

    def test_exhaustion_propagates_error(self, fetch, sleep):
        fetch.side_effect = [http_error(502) for _ in range(4)]
        with self.assertRaises(HTTPError):
            public_download.download(REQ, BASE)
        self.assertEqual(fetch.call_count, 4)
        self.assertEqual(sleep.call_count, 3)

    def test_permanent_or_disallowed_response_fails_without_retry(self, fetch, sleep):
        fetch.side_effect = [http_error(403), http_error(404), reply('https://example.org/other'),
                             http_error(429, {'Retry-After': '300'})]
        for expected in [HTTPError, HTTPError, RuntimeError, HTTPError]:
            with self.assertRaises(expected):
                public_download.download(REQ, BASE)
        sleep.assert_not_called()

    def test_respect_retry_after(self, fetch, sleep):
        fetch.side_effect = [http_error(429, {'Retry-After': '12'}), reply()]
        public_download.download(REQ, BASE)
        sleep.assert_called_once_with(12)

    def test_health_can_opt_out_of_nested_retries(self, fetch, sleep):
        fetch.side_effect = http_error(503)
        with self.assertRaises(HTTPError):
            public_download.download(REQ, BASE, retries=())
        sleep.assert_not_called()
