"""Run against the composed stack on loopback. Fail on wrong model or schema."""

import json
import os
from pathlib import Path
from urllib.request import Request, urlopen


def main() -> None:
    example = json.loads(
        (
            Path(os.getenv("INSUREIQ_ARTIFACTS", "artifacts/v1")) / "explanations.json"
        ).read_bytes()
    )["synthetic_example"]
    origin = "http://127.0.0.1:3107"
    with urlopen(origin, timeout=15) as response:
        if b"Medical cost insights" not in response.read():
            raise RuntimeError("Missing frontend")
    for route in ("predict", "explain"):
        request = Request(
            "http://127.0.0.1:8107/api/v1/" + route,
            data=json.dumps(example["profile"]).encode(),
            headers={"Content-Type": "application/json", "Origin": origin},
        )
        with urlopen(request, timeout=15) as response:
            if response.headers.get("access-control-allow-origin") != origin:
                raise RuntimeError("Invalid frontend origin")
            body = json.load(response)
        prediction = body.get("prediction", body)
        if abs(prediction["estimated_charges"] - example["prediction"]) > 0.01:
            raise RuntimeError("Frozen estimate mismatch")
        print(route, prediction["model"], prediction["estimated_charges"])


if __name__ == "__main__":
    main()
