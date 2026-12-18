import hashlib
import html
import json
import os
from typing import NamedTuple
from urllib.parse import urlparse
import requests
from bs4 import BeautifulSoup


def get_required_env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise ValueError(f"Missing required environment variable: {name}")
    return value


def parse_urls(raw_urls: str) -> list[str]:
    urls = [line.strip() for line in raw_urls.splitlines() if line.strip()]
    if not urls:
        raise ValueError("URLS must contain at least one URL")

    seen = set()
    for url in urls:
        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError(f"Invalid URL in URLS: {url}")
        if url in seen:
            raise ValueError(f"Duplicate URL in URLS: {url}")
        seen.add(url)

    return urls


def download_visible_text(url: str) -> str:
    browser_headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "it-IT,it;q=0.9,en;q=0.8",
    }
    response = requests.get(url, headers=browser_headers, timeout=30)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    return soup.get_text(separator="\n", strip=True)


def get_hash(text: str) -> str:
    return hashlib.md5(text.encode("utf-8")).hexdigest()


def parse_state_file_content(content: str) -> dict:
    state = json.loads(content)
    if not isinstance(state.get("sites"), dict):
        raise ValueError("The Gist state must contain a 'sites' object")
    return state


def load_state_from_gist(gist_token: str, gist_id: str, gist_filename: str) -> dict:
    headers = {"Authorization": f"Bearer {gist_token}"}
    response = requests.get(f"https://api.github.com/gists/{gist_id}", headers=headers, timeout=30)
    response.raise_for_status()

    files = response.json().get("files", {})
    if gist_filename not in files:
        raise ValueError(f"File '{gist_filename}' was not found in the Gist")

    return parse_state_file_content(files[gist_filename]["content"])


def save_state_to_gist(state: dict, gist_token: str, gist_id: str, gist_filename: str):
    headers = {"Authorization": f"Bearer {gist_token}"}
    content = json.dumps(state, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    payload = {"files": {gist_filename: {"content": content}}}
    response = requests.patch(f"https://api.github.com/gists/{gist_id}", json=payload, headers=headers, timeout=30)
    response.raise_for_status()


class PagesCheckResult(NamedTuple):
    current_state: dict
    changed_urls: list[str]
    errors: dict[str, Exception]


def check_pages(urls: list[str], previous_state: dict) -> PagesCheckResult:
    previous_pages = previous_state["sites"]
    pages_to_save = {url: page for url, page in previous_pages.items() if url in urls}
    changed_urls = []
    errors = {}

    for url in urls:
        try:
            new_hash = get_hash(download_visible_text(url))
            old_hash = previous_pages.get(url, {}).get("hash")
            pages_to_save[url] = {"hash": new_hash}
            if old_hash != new_hash:
                changed_urls.append(url)
        except Exception as error:
            errors[url] = error

    return PagesCheckResult({"sites": pages_to_save}, changed_urls, errors)


def build_telegram_message(changed_urls: list[str]) -> str:
    heading = "Web page updated!" if len(changed_urls) == 1 else "Web pages updated!"
    links = [
        f'<a href="{html.escape(url, quote=True)}">{html.escape(url)}</a>'
        for url in changed_urls
    ]
    return f"<b>{heading}</b>\n" + "\n".join(links)


def send_telegram(message: str, telegram_token: str, telegram_chat_id: str):
    endpoint = f"https://api.telegram.org/bot{telegram_token}/sendMessage"
    payload = {"chat_id": telegram_chat_id, "text": message, "parse_mode": "HTML"}
    response = requests.post(endpoint, json=payload, timeout=10)
    response.raise_for_status()


def monitor_webpages():
    urls = parse_urls(get_required_env("URLS"))
    telegram_token = get_required_env("TELEGRAM_TOKEN")
    telegram_chat_id = get_required_env("TELEGRAM_CHAT_ID")
    gist_token = get_required_env("GIST_TOKEN")
    gist_id = get_required_env("GIST_ID")
    gist_filename = get_required_env("GIST_FILENAME")

    previous_state = load_state_from_gist(gist_token, gist_id, gist_filename)
    current_state, changed_urls, errors = check_pages(urls, previous_state)

    if changed_urls:
        send_telegram(build_telegram_message(changed_urls), telegram_token, telegram_chat_id)
        print(f"Changes detected for {len(changed_urls)} page(s). Notification sent.")
    else:
        print("No changes detected.")

    if current_state != previous_state:
        save_state_to_gist(current_state, gist_token, gist_id, gist_filename)

    for url, error in errors.items():
        print(f"Error checking {url}: {error}")

    if errors:
        raise SystemExit("Some pages could not be checked.")


def main():
    try:
        monitor_webpages()
    except Exception as error:
        raise SystemExit(f"Error: {error}")


if __name__ == "__main__":
    main()
