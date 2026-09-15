import os
import sys
import time
from datetime import datetime, timezone

import requests


DEFAULT_TIMEOUT_SECONDS = 30
DEFAULT_TARGET_URL = "https://bhashaai.streamlit.app/app"
MAX_ATTEMPTS = 3
SLEEP_PAGE_MARKERS = (
    "this app has gone to sleep due to inactivity",
    "would you like to wake it back up",
)
    

def get_target_url() -> str:
    target_url = (
        os.getenv("KEEP_ALIVE_URL", "").strip()
        or DEFAULT_TARGET_URL
    )
    if not target_url:
        raise ValueError("No keep-alive target URL is configured.")
    return target_url


def ping(url: str, timeout_seconds: int) -> requests.Response:
    headers = {
        "User-Agent": "BhashaAI-KeepAlive/1.0",
        "Cache-Control": "no-cache",
    }
    return requests.get(
        url,
        headers=headers,
        params={"keep_alive": int(time.time())},
        timeout=timeout_seconds,
    )


def is_sleep_page(response: requests.Response) -> bool:
    body = response.text.lower()
    return any(marker in body for marker in SLEEP_PAGE_MARKERS)


def main() -> int:
    timestamp = datetime.now(timezone.utc).isoformat()
    timeout_seconds = int(os.getenv("KEEP_ALIVE_TIMEOUT", DEFAULT_TIMEOUT_SECONDS))

    try:
        target_url = get_target_url()
        response = None
        last_error = None
        for attempt in range(1, MAX_ATTEMPTS + 1):
            try:
                response = ping(target_url, timeout_seconds)
                break
            except requests.RequestException as exc:
                last_error = exc
                if attempt < MAX_ATTEMPTS:
                    time.sleep(5)

        if response is None:
            raise last_error or RuntimeError("No response received from keep-alive target.")

        print(
            f"[{timestamp}] keep-alive ping -> {target_url} "
            f"status={response.status_code} elapsed={response.elapsed.total_seconds():.2f}s"
        )

        if not 200 <= response.status_code < 400:
            print(f"Unexpected status code: {response.status_code}", file=sys.stderr)
            return 1

        if is_sleep_page(response):
            print(
                "The target returned Streamlit's sleep page. "
                "The host requires a manual wake-up or an always-on plan.",
                file=sys.stderr,
            )
            return 1

        return 0
    except Exception as exc:
        print(f"[{timestamp}] keep-alive ping failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
