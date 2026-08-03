# Monitor webpages

This script checks a list of web pages every 10 minutes and sends a Telegram
message when their visible text changes. The last hash for each page is kept in
one file inside a GitHub Gist, so it is available to the next GitHub Actions run.

## Before you start

You need a Telegram bot, a secret Gist and a GitHub personal access token.

### Create the Telegram bot

Open Telegram, find `@BotFather` and send `/newbot`. Follow the prompts and copy
the bot token. To find the chat ID that will receive the messages, send `/start`
to `@userinfobot`.

### Create the Gist

Create a secret Gist at [gist.github.com](https://gist.github.com). Add one file
named `last_hashes.json`. Its initial content can simply be:

```json
{
  "sites": {}
}
```

Copy the Gist ID from its URL. In a URL such as
`https://gist.github.com/username/abc123`, the ID is `abc123`.

The first run adds one hash for every configured page. It also sends a
notification because every page is new to the monitor. The file must always
contain valid JSON; the workflow reports an error instead of replacing malformed
content.

### Create the access token

The token provided automatically to GitHub Actions cannot update a Gist. Create
a classic personal access token from GitHub's developer settings and enable only
the `gist` scope. Keep the token: GitHub only shows it once.

## Repository secrets

Open the repository on GitHub, then go to **Settings → Secrets and variables →
Actions**. Add these repository secrets:

| Name | Value |
| --- | --- |
| `TELEGRAM_TOKEN` | Token created by BotFather |
| `TELEGRAM_CHAT_ID` | ID of the Telegram chat that receives notifications |
| `GIST_TOKEN` | Classic personal access token with the `gist` scope |
| `GIST_ID` | ID copied from the Gist URL |
| `GIST_FILENAME` | Name of the file in the Gist, for example `last_hashes.json` |
| `URLS` | One complete URL per line |

The `URLS` secret can contain one page or many. Use GitHub's multiline secret
field and write each address on its own line:

```text
https://example.com/
https://example.org/news
https://status.example.net/
```

Empty lines are ignored. Each URL must begin with `http://` or `https://`, and the
same URL cannot appear twice.

## What is stored in the Gist

The Gist contains one `sites` entry for each URL currently listed in the `URLS`
secret. The URL is the key, and its value contains the MD5 hash of the latest visible
text downloaded from that page. After checking the three example URLs above,
the file will look like this:

```json
{
  "sites": {
    "https://example.com/": {
      "hash": "7d793037a0760186574b0282f2f435e7"
    },
    "https://example.org/news": {
      "hash": "098f6bcd4621d373cade4e832627b4f6"
    },
    "https://status.example.net/": {
      "hash": "5d41402abc4b2a76b9719d911017c592"
    }
  }
}
```

Notifications will be send when at least one webpage hash differs from the corresponding one stored in the gist file. 

## Running the monitor

The workflow runs every 10 minutes. GitHub Actions schedules are not exact and
may start later when GitHub is busy. You can run it immediately from the
repository's **Actions** tab with **Run workflow**.

When one or more pages change, Telegram receives a single message listing all of
them. If one page cannot be downloaded, the script still checks the others and
the workflow is marked as failed so the error remains visible in Actions. The
last valid hash for the failed page is not overwritten.

Removing a URL from the `URLS` secret also removes its saved hash on the next
successful run. Adding it again later treats it as a new page and sends a
notification.

To stop monitoring, disable the workflow from the **Actions** tab.

## Run locally

Install the dependencies in a virtual environment:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Export the same variables used by the workflow. A multiline value can be quoted
in a shell:

```bash
export URLS='https://example.com/
https://example.org/news'
export TELEGRAM_TOKEN='...'
export TELEGRAM_CHAT_ID='...'
export GIST_TOKEN='...'
export GIST_ID='...'
export GIST_FILENAME='last_hashes.json'
```

The script expects the GitHub token under `GITHUB_TOKEN`, matching the workflow,
so map it before running:

```bash
export GITHUB_TOKEN="$GIST_TOKEN"
python monitor.py
```
