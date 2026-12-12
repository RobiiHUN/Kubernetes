import math
import os
import socket
import time

from flask import Flask, jsonify, request

app = Flask(__name__)


@app.get("/api/message")
def message():
    return jsonify(
        message="Hello from Python version 2.0!",
        application="F9ILEX Kubernetes homework",
    )


@app.get("/api/info")
def info():
    return jsonify(
        hostname=socket.gethostname(),
        version=os.getenv("APP_VERSION", "2.0"),
    )


@app.get("/health")
def health():
    return jsonify(status="ok"), 200


@app.get("/api/compute")
def compute():
    try:
        seconds = float(request.args.get("seconds", "5"))
    except ValueError:
        return jsonify(error="seconds must be a number"), 400

    if not math.isfinite(seconds) or seconds <= 0:
        return jsonify(error="seconds must be positive and finite"), 400

    duration = min(seconds, 15.0)
    started = time.monotonic()
    deadline = started + duration

    candidate = 2
    prime_count = 0

    while time.monotonic() < deadline:
        is_prime = True

        for divisor in range(2, math.isqrt(candidate) + 1):
            if candidate % divisor == 0:
                is_prime = False
                break

        if is_prime:
            prime_count += 1

        candidate += 1

    return jsonify(
        hostname=socket.gethostname(),
        execution_time=round(time.monotonic() - started, 3),
        calculation="prime numbers",
        result=prime_count,
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
