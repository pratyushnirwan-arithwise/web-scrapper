import time

import requests

from .config import DELAY, HEADERS, TIMEOUT


def get_text(url):
    response = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
    response.raise_for_status()
    time.sleep(DELAY)
    return response.text


def get_json(url, params=None):
    response = requests.get(url, params=params, headers=HEADERS, timeout=TIMEOUT)
    response.raise_for_status()
    time.sleep(DELAY)
    return response.json()
