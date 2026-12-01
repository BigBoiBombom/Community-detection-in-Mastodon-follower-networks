import time
import json
import requests
import logging
import sys
import os
import re
from datetime import datetime

INSTANCES = [
    "https://musicworld.social",
    "https://ioc.exchange",
    "https://hostux.social"
]
# Access tokens are read from environment variables, one per instance:
#   https://hostux.social -> MASTODON_TOKEN_HOSTUX_SOCIAL
# They can also be put in a local .env file (see .env.example).
TOKEN_ENV_PREFIX = "MASTODON_TOKEN_"
# The collected JSON files and the generated CSV files are stored here.
DATA_DIR = "data"

seen_accounts = set()
to_process_accounts = set()
gathered_data = {}


class MissingTokenError(RuntimeError):
    """Raised when no access token is configured for an instance."""


def token_env_var(instance_url):
    """Name of the environment variable that holds the token for an instance.

    https://hostux.social -> MASTODON_TOKEN_HOSTUX_SOCIAL
    """
    host = instance_url.split("://", 1)[-1].strip("/")
    return TOKEN_ENV_PREFIX + re.sub(r"[^0-9A-Za-z]", "_", host).upper()


def load_env_file(path=".env", environ=None):
    """Load KEY=value lines from a local .env file, if there is one.

    Lines starting with # are comments. Variables that are already set
    in the environment are not overridden.
    """
    if environ is None:
        environ = os.environ
    if not os.path.isfile(path):
        return
    with open(path, encoding="utf-8-sig") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            if key and value and not environ.get(key):
                environ[key] = value


def get_access_token(instance_url, environ=None):
    if environ is None:
        environ = os.environ
    var = token_env_var(instance_url)
    token = environ.get(var, "").strip()
    if not token:
        raise MissingTokenError(
            f"No access token for {instance_url}. Set the environment variable "
            f"{var} or add it to a .env file (see .env.example)."
        )
    return token


def check_access_tokens(instances, environ=None):
    """Fail early, naming every instance that has no token configured."""
    missing = []
    for instance_url in instances:
        try:
            get_access_token(instance_url, environ)
        except MissingTokenError:
            missing.append(token_env_var(instance_url))
    if missing:
        raise MissingTokenError(
            "Missing Mastodon access token(s): " + ", ".join(missing)
            + ". Set them as environment variables or in a .env file (see .env.example)."
        )


def get_headers(instance_url):
    return {
        "Authorization": f"Bearer {get_access_token(instance_url)}"
    }


def save_data(data, filename, mode='w'):
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(os.path.join(DATA_DIR, filename), mode) as f:
        json.dump(data, f, indent=4)
    print(f"Data saved to {filename}")


def check_rate_limit(response):
    remaining = int(response.headers.get('X-RateLimit-Remaining', 1))
    reset_time_str = response.headers.get('X-RateLimit-Reset', time.time())

    try:
        reset_time = datetime.fromisoformat(reset_time_str.replace('Z', '+00:00')).timestamp()
    except Exception:
        reset_time = time.time()

    if remaining <= 5:
        sleep_time = max(reset_time - time.time(), 0)
        print(f"Approaching rate limit. Sleeping for {sleep_time + 1} seconds...")
        time.sleep(sleep_time + 1)
    else:
        print(f"Remaining rate limit: {remaining}")


def exponential_backoff(attempts):
    delay = min(2 ** attempts, 60)
    print(f"Backing off for {delay} seconds")
    time.sleep(delay)


def fetch_paginated_data(url, instance_url, maxAccounts=1000):
    data = []
    attempts = 0
    while url:
        try:
            response = requests.get(url, headers=get_headers(instance_url))

            check_rate_limit(response)

            if response.status_code == 200:
                data.extend(response.json())
                
                if "next" in response.links:
                    url = response.links["next"]["url"]
                else:
                    print(f"All pages fetched for {url}")
                    url = None
            else:
                print(f"Error fetching data from {url}. Status: {response.status_code}")
                break

            if len(data) >= maxAccounts:
                print(f"Reached max accounts limit: {maxAccounts}. Stopping fetch.")
                break

            time.sleep(0.5)
            attempts = 0

        except requests.exceptions.RequestException as e:
            print(f"Request failed: {e}")
            attempts += 1
            if attempts > 5:
                print("Max retries reached. Exiting.")
                break
            exponential_backoff(attempts)

    return data


def setup_logging(log_file="program.log"):
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler(sys.stdout)
        ]
    )
    logging.info("Logging setup complete.")


def log_info(message):
    logging.info(message)