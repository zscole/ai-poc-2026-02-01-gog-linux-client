# GOG Linux Client

A proof of concept native Linux client for GOG.com that demonstrates browsing, searching, and platform filtering.

## What it does

This CLI tool interfaces with GOG's catalog API to browse games, search by title, filter for Linux-compatible games, and analyze platform availability. It identifies games with native Linux support, Steam Deck compatibility, and provides catalog statistics to understand the Linux gaming landscape on GOG.

## Setup

```bash
pip install -r requirements.txt
```

## Usage

Browse popular games:
```bash
python gog_client.py browse --limit 10
```

Search for specific games:
```bash
python gog_client.py search "cyberpunk"
```

Find Linux-compatible games:
```bash
python gog_client.py linux-games
```

Get catalog statistics:
```bash
python gog_client.py stats
```

Get game details:
```bash
python gog_client.py details "witcher"
```

## Source

Based on GOG's announcement of developing a native Linux client as reported by XDA Developers. Uses GOG's public catalog API at https://catalog.gog.com/v1/catalog for real game data and pricing.