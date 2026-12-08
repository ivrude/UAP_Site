"""Gunicorn settings (env-overridable)."""
import os

bind = "0.0.0.0:8000"
# gthread: idle keep-alive / browser preconnect sockets don't block a worker
# (the default sync worker gets killed by WORKER TIMEOUT on them).
worker_class = "gthread"
workers = int(os.environ.get("GUNICORN_WORKERS", "2"))
threads = int(os.environ.get("GUNICORN_THREADS", "4"))
timeout = int(os.environ.get("GUNICORN_TIMEOUT", "30"))
keepalive = 5
accesslog = "-"
control_socket_disable = True
