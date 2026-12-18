import hashlib
import html
import json
import os
from urllib.parse import urlparse
import requests
from bs4 import BeautifulSoup


def get_required_env(name):
    value = os.environ.get(name, "").strip()
    if not value:
        raise ValueError(f"Missing required environment variable: {name}")
    return value


def parse_urls(raw_urls):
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


def get_page_content(url):
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "it-IT,it;q=0.9,en;q=0.8",
    }
    response = requests.get(url, headers=headers, timeout=30)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    return soup.get_text(separator="\n", strip=True)


def get_hash(text):
    return hashlib.md5(text.encode("utf-8")).hexdigest()


def parse_state(content):
    try:
        state = json.loads(content.strip())
    except json.JSONDecodeError as error:
        raise ValueError("The Gist state contains invalid JSON") from error

    if not isinstance(state, dict):
        raise ValueError("The Gist state must be a JSON object")

    sites = state.get("sites")
    if not isinstance(sites, dict):
        raise ValueError("The Gist state must contain a 'sites' object")

    for site in sites.values():
        if not isinstance(site, dict) or not isinstance(site.get("hash"), str):
            raise ValueError("The Gist contains an invalid site entry")

    return state


def load_state_from_gist(github_token, gist_id, gist_filename):
    headers = {"Authorization": f"Bearer {github_token}"}
    response = requests.get(f"https://api.github.com/gists/{gist_id}", headers=headers, timeout=30)
    response.raise_for_status()

    files = response.json().get("files", {})
    if gist_filename not in files:
        raise ValueError(f"File '{gist_filename}' was not found in the Gist")

    return parse_state(files[gist_filename]["content"])


def save_state_to_gist(state, github_token, gist_id, gist_filename):
    headers = {"Authorization": f"Bearer {github_token}"}
    content = json.dumps(state, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    payload = {"files": {gist_filename: {"content": content}}}
    response = requests.patch(f"https://api.github.com/gists/{gist_id}", json=payload, headers=headers, timeout=30)
    response.raise_for_status()


def check_sites(urls, previous_state, fetch_page=None):
    if fetch_page is None:
        fetch_page = get_page_content

    previous_sites = previous_state["sites"]
    current_sites = {url: previous_sites[url] for url in urls if url in previous_sites}
    changed_urls = []
    errors = []

    for url in urls:
        try:
            new_hash = get_hash(fetch_page(url))
            old_hash = previous_sites.get(url, {}).get("hash")
            current_sites[url] = {"hash": new_hash}
            if old_hash != new_hash:
                changed_urls.append(url)
        except Exception as error:
            errors.append((url, error))

    return {"sites": current_sites}, changed_urls, errors


def build_telegram_message(changed_urls):
    heading = "Web page updated!" if len(changed_urls) == 1 else "Web pages updated!"
    links = [
        f'<a href="{html.escape(url, quote=True)}">{html.escape(url)}</a>'
        for url in changed_urls
    ]
    return f"<b>{heading}</b>\n" + "\n".join(links)


def send_telegram(message, telegram_token, telegram_chat_id):
    endpoint = f"https://api.telegram.org/bot{telegram_token}/sendMessage"
    payload = {"chat_id": telegram_chat_id, "text": message, "parse_mode": "HTML"}
    response = requests.post(endpoint, json=payload, timeout=10)
    response.raise_for_status()


def run():
    urls = parse_urls(get_required_env("URLS"))
    telegram_token = get_required_env("TELEGRAM_TOKEN")
    telegram_chat_id = get_required_env("TELEGRAM_CHAT_ID")
    github_token = get_required_env("GITHUB_TOKEN")
    gist_id = get_required_env("GIST_ID")
    gist_filename = get_required_env("GIST_FILENAME")

    previous_state = load_state_from_gist(github_token, gist_id, gist_filename)
    current_state, changed_urls, errors = check_sites(urls, previous_state)

    if changed_urls:
        send_telegram(build_telegram_message(changed_urls), telegram_token, telegram_chat_id)
        print(f"Changes detected for {len(changed_urls)} site(s). Notification sent.")
    else:
        print("No changes detected.")

    if current_state != previous_state:
        save_state_to_gist(current_state, github_token, gist_id, gist_filename)

    for url, error in errors:
        print(f"Error checking {url}: {error}")

    return 1 if errors else 0


def main():
    try:
        return run()
    except Exception as error:
        print(f"Error: {error}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
