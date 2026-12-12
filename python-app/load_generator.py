import logging
import math
import os
import time
from concurrent.futures import ThreadPoolExecutor

import requests

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)


def run():
    backend = os.environ["BACKEND_URL"].rstrip("/")
    interval = float(os.environ["REQUEST_INTERVAL"])
    duration = float(os.environ["COMPUTE_DURATION"])
    concurrency = int(os.environ["CONCURRENT_REQUESTS"])

    if not math.isfinite(interval) or interval < 0:
        raise ValueError("Invalid REQUEST_INTERVAL")
    if not math.isfinite(duration) or not 0 < duration <= 15:
        raise ValueError("Invalid COMPUTE_DURATION")
    if not 1 <= concurrency <= 50:
        raise ValueError("CONCURRENT_REQUESTS must be between 1 and 50")

    logging.info(
        "backend=%s interval=%s duration=%s concurrency=%s",
        backend, interval, duration, concurrency,
    )

    def send_request(number):
        try:
            response = requests.get(
                f"{backend}/api/compute",
                params={"seconds": duration},
                timeout=(5, 120),
            )
            response.raise_for_status()
            logging.info("Request %s: %s", number, response.json())
        except (requests.RequestException, ValueError) as error:
            logging.error("Request %s failed: %s", number, error)

    with ThreadPoolExecutor(max_workers=concurrency) as executor:
        while True:
            list(executor.map(send_request, range(1, concurrency + 1)))
            time.sleep(interval)
