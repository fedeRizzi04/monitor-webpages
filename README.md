# Monitor webpage

A simple script to monitor a webpage for changes. It fetches the page with `requests`, parses it with `BeautifulSoup`, and compares an MD5 hash of the content with the previous one. If the hash changes, it sends a Telegram message and updates the stored hash.

The hash is stored in a GitHub Gist so it persists between runs. The script is executed automatically every 10 minutes via GitHub Actions.

## Setup

### Telegram bot

1. Open Telegram and search for @BotFather
2. Send `/newbot` and follow the instructions
3. Save the token it gives you
4. Search for @userinfobot and send `/start` to get your chat ID

### GitHub Gist

1. Go to gist.github.com
2. Create a new secret gist with with a file, for example named `last_hash.txt`, and content `init`
3. Copy the ID from the URL: `gist.github.com/yourusername/GIST_ID`

### Personal Access Token

The default GitHub Actions token does not have access to Gists, so you need a classic personal access token.

1. Go to github.com/settings/tokens
2. Click "Generate new token (classic)"
3. Check only the `gist` scope
4. Copy the token (starts with `ghp_`)

### Repository secrets

Go to Settings > Secrets and variables > Actions and add the following secrets:

| Name | Value |
|------|-------|
| `TELEGRAM_TOKEN` | the token from BotFather |
| `TELEGRAM_CHAT_ID` | your chat ID |
| `GIST_ID` | the Gist ID |
| `GIST_FILENAME` | filename of the file in the gist |
| `URL` | the URL to monitor |
| `GIST_TOKEN` | the personal access token |

## Usage

The workflow runs automatically every 10 minutes. Note that GitHub Actions does not guarantee exact scheduling on free plans — jobs can be delayed by 15-30 minutes. For this use case that is fine.

You can also trigger it manually from the Actions tab.

To stop monitoring, go to Actions, select the workflow, and click Disable workflow. Note that the first workflow run will trigger a Telegram message because the content of the gist is `init`, that is different from an MD5 hash. 