"""Exercise the configured, already migrated API over a temporary loopback socket."""

import json
import socket
import threading
import time
from pathlib import Path
from urllib.request import Request, urlopen

import uvicorn


def main() -> None:
    example = json.loads(Path("docs/evaluation.json").read_bytes())["explanations"][
        "synthetic_example"
    ]
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        base = f"http://127.0.0.1:{sock.getsockname()[1]}"
        server = uvicorn.Server(
            uvicorn.Config(
                "backend.app.main:app", access_log=False, proxy_headers=False
            )
        )
        thread = threading.Thread(
            target=server.run, kwargs={"sockets": [sock]}, daemon=True
        )
        thread.start()
        try:
            deadline = time.monotonic() + 60
            while not server.started:
                if not thread.is_alive() or time.monotonic() > deadline:
                    raise RuntimeError("Startup failed")
                time.sleep(0.1)
            with urlopen(base + "/ready", timeout=10) as response:
                print(json.load(response))
            for route in ("predict", "explain"):
                request = Request(
                    base + "/api/v1/" + route,
                    data=json.dumps(example["profile"]).encode(),
                    headers={"Content-Type": "application/json"},
                )
                with urlopen(request, timeout=10) as response:
                    body = json.load(response)
                result = body.get("prediction", body)
                if abs(result["estimated_charges"] - example["prediction"]) > 0.01:
                    raise RuntimeError("Prediction differs from the frozen example")
                print(route, result["estimated_charges"], result["prediction_interval"])
        finally:
            server.should_exit = True
            thread.join(10)


if __name__ == "__main__":
    main()
