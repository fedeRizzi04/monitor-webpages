import requests
import hashlib
import os
from bs4 import BeautifulSoup

url = os.environ.get("URL")
telegram_token = os.environ.get("TELEGRAM_TOKEN")
telegram_chat_id = os.environ.get("TELEGRAM_CHAT_ID")
github_token = os.environ.get("GITHUB_TOKEN")
gist_id = os.environ.get("GIST_ID")
gist_filename = os.environ.get("GIST_FILENAME")


def get_page_content(url):
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "it-IT,it;q=0.9,en;q=0.8",
    }
    response = requests.get(url, headers=headers, timeout=30)  
    response.raise_for_status()
    soup = BeautifulSoup(response.text, 'html.parser')
    return soup.get_text(separator='\n', strip=True)

def get_hash(text):
    return hashlib.md5(text.encode('utf-8')).hexdigest()

def save_hash_to_gist(new_hash):
    headers = {"Authorization": f"token {github_token}"}
    payload = {"files": {gist_filename: {"content": new_hash}}}
    requests.patch(f"https://api.github.com/gists/{gist_id}", json=payload, headers=headers)

def load_hash_from_gist():
    headers = {"Authorization": f"token {github_token}"}
    response = requests.get(f"https://api.github.com/gists/{gist_id}", headers=headers)
    response.raise_for_status()
    return response.json()["files"][gist_filename]["content"].strip()

def send_telegram(message):
    endpoint = f"https://api.telegram.org/bot{telegram_token}/sendMessage"
    payload = {
        "chat_id": telegram_chat_id,
        "text": message,
        "parse_mode": "HTML"
    }
    response = requests.post(endpoint, json=payload, timeout=10)
    response.raise_for_status()

def main():
    try:
        content = get_page_content(url)
        new_hash = get_hash(content)
        old_hash = load_hash_from_gist()

        if old_hash != new_hash:
            save_hash_to_gist(new_hash)
            send_telegram(f"""
            <b>Web page updated!</b>\n
            <a href="{url}">Check it out</a>
            """ )
            print("Changes detected! Notification sent.")
        else:
            print("No changes detected.")

    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main()