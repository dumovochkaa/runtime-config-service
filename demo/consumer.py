import json
import time
from urllib.error import HTTPError, URLError
from urllib.request import ProxyHandler, build_opener


CONFIG_URL = (
    "http://127.0.0.1:8000/"
    "runtime/configs/delivery-service"
)
POLL_INTERVAL_SECONDS = 3
HTTP_CLIENT = build_opener(ProxyHandler({}))


def load_config() -> dict:
    with HTTP_CLIENT.open(CONFIG_URL, timeout=2) as response:
        return json.load(response)


def main() -> None:
    last_version = None
    last_config = None
    request_failed = False

    print("Config consumer started")
    print(f"Polling: {CONFIG_URL}")

    try:
        while True:
            try:
                config = load_config()
                current_version = config["version_number"]

                if request_failed:
                    print("Config service recovered")
                    request_failed = False

                if current_version != last_version:
                    payload = config["payload"]
                    print()
                    print(
                        f"New config detected: "
                        f"{last_version} -> {current_version}"
                    )
                    print("Delivery price:", payload["delivery_price"])
                    print(
                        "Free delivery:",
                        payload["free_delivery_enabled"],
                    )
                    print(
                        "Max active orders:",
                        payload["max_active_orders"],
                    )
                    last_version = current_version
                    last_config = config

            except (HTTPError, URLError, TimeoutError) as error:
                if not request_failed:
                    print("Config update failed:", error)
                    if last_config is not None:
                        print(
                            "Keeping last known version:",
                            last_config["version_number"],
                        )
                    request_failed = True

            time.sleep(POLL_INTERVAL_SECONDS)
    except KeyboardInterrupt:
        print("\nConfig consumer stopped")


if __name__ == "__main__":
    main()
