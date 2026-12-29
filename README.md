# FitCheck Studio — HackTheFashion Global '26

Virtual try-on commerce and size/return-risk advisor supporting the **Clothsy AI try-on API** (with a local PIL composite fallback for offline testing).

## Quick Start

```bash
cd /home/charizard/hackathons/hackthefashion-wardrobe-tryon
pip install -r requirements.txt
# Optional: set CLOTHSY_API_KEY and CLOTHSY_API_URL for live photorealistic Clothsy try-on
PYTHONPATH=src uvicorn fitcheck_studio.server:app --host 127.0.0.1 --port 8013
```

Open **http://127.0.0.1:8013**.

## Run Tests

```bash
PYTHONPATH=src pytest -v
```
