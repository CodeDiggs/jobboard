"""One web worker shares its attached disk with the approved-feed refresher."""
import os
from threading import Thread

bind = "0.0.0.0:" + os.environ.get("PORT", "10000")
workers = 1
worker_class = "gthread"
threads = 4
timeout = 90
graceful_timeout = 25
control_socket_disable = True


def post_worker_init(worker):
    if os.environ.get("JOBBOARD_REFRESH_OPEN", "").lower() == "true":
        from utils.hosted_refresh import run_refresh_loop
        Thread(target=run_refresh_loop, args=(worker.wsgi,), daemon=True, name="open-job-feeds").start()
