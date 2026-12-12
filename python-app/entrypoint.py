import os

mode = os.getenv("APP_MODE", "server")

if mode == "server":
    os.execvp(
        "gunicorn",
        [
            "gunicorn",
            "--bind", "0.0.0.0:5000",
            "--workers", "1",
            "--worker-class", "gthread",
            "--threads", "4",
            "--timeout", "60",
            "--access-logfile", "-",
            "--error-logfile", "-",
            "app:app",
        ],
    )
elif mode == "load-generator":
    from load_generator import run
    run()
else:
    raise SystemExit(f"Unknown APP_MODE: {mode}")
