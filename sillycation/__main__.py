"""Run both local servers with python -m sillycation."""

import os
import time
from threading import Thread

from sillycation.adapters.api.__main__ import api_server
from sillycation.adapters.ui.app import run


def main() -> None:
    if os.getenv("SILLYCATION_API_URL"):
        run()
        return

    api = api_server()
    worker = Thread(target=api.run, daemon=True)
    worker.start()
    try:
        for _ in range(150):
            if api.started:
                run()
                return
            if not worker.is_alive():
                raise RuntimeError(
                    "The API failed to start. Check its configuration and port 8000."
                )
            time.sleep(0.1)
        raise TimeoutError("The API did not start in time.")
    finally:
        api.should_exit = True
        worker.join(timeout=5)


if __name__ == "__main__":
    main()
