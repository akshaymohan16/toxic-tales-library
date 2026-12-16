"""Retry transient errors only on anonymous, read-only archive downloads."""
import time
from http.client import IncompleteRead
from urllib.error import HTTPError, URLError
from urllib.request import urlopen


def download(request, base, *, retries=(2, 5, 10)):
    for attempt in range(len(retries) + 1):
        try:
            with urlopen(request, timeout=60) as response:
                if response.status != 200 or not response.geturl().startswith(base):
                    raise RuntimeError('Unexpected public response')
                data = response.read(100_000_001)
                if len(data) > 100_000_000:
                    raise RuntimeError('Oversized public file')
                return data, response.headers.get_content_type()
        except (URLError, TimeoutError, ConnectionError, IncompleteRead) as exc:
            if isinstance(exc, HTTPError):
                exc.close()
                if exc.code not in {408, 429, 500, 502, 503, 504}:
                    raise
            elif isinstance(exc, URLError) and not isinstance(
                    exc.reason, (ConnectionError, TimeoutError)):
                raise
            if attempt == len(retries):
                raise
            delay = retries[attempt]
            if isinstance(exc, HTTPError) and exc.headers:
                wait = exc.headers.get('Retry-After', '')
                if wait:
                    if not wait.isdecimal() or int(wait) > 60:
                        raise
                    delay = max(delay, int(wait))
            print(f'Archive GET {request.selector} failed ({exc}). '
                  f'Retrying in {delay}s ({attempt + 1}/{len(retries)}).', flush=True)
            time.sleep(delay)
