# FLUX Image Generator

A web app that generates images using Black Forest Labs' FLUX.1-dev model via the HuggingFace Inference API. No GPU required.

---

## File Structure

```
flux-app/
├── app.py              ← Flask backend + entire UI embedded inside
├── requirements.txt    ← Python dependencies
├── .env                ← Your HuggingFace token (create this yourself)
├── .env.example        ← Template for .env
└── .gitignore
```

> The entire frontend (HTML, CSS, JS) is embedded directly inside `app.py`.
> There are no separate static files to serve or misconfigure.

---

## Setup (Step by Step)

### 1. Prerequisites

Make sure you have **Python 3.9+** installed:
```bash
python --version
```

### 2. Create project folder

```bash
mkdir flux-app
cd flux-app
```

Copy `app.py`, `requirements.txt`, `.env.example` into this folder.

### 3. Create a virtual environment (recommended)

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Mac / Linux
python3 -m venv venv
source venv/bin/activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Get your HuggingFace token

1. Go to https://huggingface.co/settings/tokens
2. Click **New token** → name it anything → Role: **Read**
3. Copy the token (starts with `hf_`)
4. Accept the FLUX.1-dev model license at:
   https://huggingface.co/black-forest-labs/FLUX.1-dev

### 6. Create your .env file

```bash
# Windows
copy .env.example .env

# Mac / Linux
cp .env.example .env
```

Open `.env` and replace `hf_your_token_here` with your actual token:
```
HF_TOKEN=hf_xxxxxxxxxxxxxxxxxxxx
```

### 7. Run the app

```bash
python app.py
```

You should see:
```
==============================
  FLUX IMAGE GENERATOR
==============================
  URL   : http://localhost:5000
  ✓ Token loaded (hf_xxxxxx...)
  ✓ Ready — open http://localhost:5000
```

### 8. Open the UI

Open your browser and go to:
```
http://localhost:5000
```

⚠️  **IMPORTANT**: Always use `http://localhost:5000` — never open the HTML file directly from your file system (`file:///...`). Opening it as a file will silently block all API calls.

---

## Usage

1. Type a prompt describing the image you want
2. Optionally adjust Width, Height (256–2048px), and Steps (1–50)
3. Click **Generate Image** — wait 30–90 seconds
4. Download the result with the **Download** button

**Tip**: Press `Ctrl+Enter` (or `Cmd+Enter` on Mac) to generate quickly.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `Cannot reach localhost:5000` | Make sure `python app.py` is still running in your terminal |
| `Invalid HuggingFace token` | Check your `.env` file — token must start with `hf_` |
| `Model loading` error | Wait 20–30 seconds and try again (model is cold-starting) |
| Page shows nothing / blank | Use `http://localhost:5000`, not `file:///` |
| `HF_TOKEN not set` warning | You forgot to create `.env` — see Step 6 above |
| Import errors on startup | Run `pip install -r requirements.txt` again |

---

## Notes

- Generation takes **30–90 seconds** depending on steps and server load
- Default 1024×1024 at 28 steps is a good balance of speed and quality
- Lower steps (10–15) = faster but less detailed
- Higher steps (40–50) = slower but sharper
- The HuggingFace free tier may queue your request during peak hours
