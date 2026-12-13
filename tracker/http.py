"""Tiny HTTP helper using only the standard library."""

import json
import time
import urllib.error
import urllib.request

USER_AGENT = "canada-tech-internships-tracker/0.2 (+https://github.com/fxtiion-sys)"


class FetchError(Exception):
    pass


def get_json(url, timeout=25, retries=2):
    """GET a URL and parse JSON. Retries on network errors and 5xx."""
    request = urllib.request.Request(url, headers={
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
    })
    last_error = None
    for attempt in range(retries + 1):
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            last_error = e
            if e.code < 500 and e.code != 429:
                break  # 404 etc. will not fix itself
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
            last_error = e
        if attempt < retries:
            time.sleep(2 * (attempt + 1))
    raise FetchError(f"{url}: {last_error}")
