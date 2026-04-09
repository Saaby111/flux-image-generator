from flask import Flask, request, jsonify, Response
from flask_cors import CORS
import requests
import base64
import os
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
CORS(app)

HF_TOKEN = os.getenv("HF_TOKEN")
API_URL = "https://router.huggingface.co/hf-inference/models/black-forest-labs/FLUX.1-schnell"


def detect_image_format(image_bytes):
    """Detect image format by magic bytes — no imghdr needed (removed in Python 3.13)"""
    if image_bytes[:8] == b'\x89PNG\r\n\x1a\n':
        return 'png'
    elif image_bytes[:3] == b'\xff\xd8\xff':
        return 'jpeg'
    elif image_bytes[:4] == b'RIFF' and image_bytes[8:12] == b'WEBP':
        return 'webp'
    return 'jpeg'  # FLUX.1-schnell default


def query_hf_api(payload):
    headers = {"Authorization": f"Bearer {HF_TOKEN}"}
    return requests.post(API_URL, headers=headers, json=payload, timeout=120)


# ── ROUTES ────────────────────────────────────────────────────────────────────

@app.route('/')
def index():
    """Serve the UI — HTML is embedded so no static file serving issues"""
    return Response(HTML_PAGE, mimetype='text/html')


@app.route('/generate', methods=['POST'])
def generate_image():
    try:
        data = request.json
        prompt = data.get('prompt', '').strip()
        width  = data.get('width', 1024)
        height = data.get('height', 1024)
        steps  = data.get('steps', 28)

        if not prompt:
            return jsonify({'error': 'Prompt is required'}), 400

        if not HF_TOKEN:
            return jsonify({
                'error': 'HuggingFace token not configured.',
                'help': 'Add HF_TOKEN=your_token to your .env file'
            }), 401

        print(f"\n→ Generating: {prompt[:70]}...")
        print(f"  Size: {width}×{height}  Steps: {steps}")

        response = query_hf_api({
            "inputs": prompt,
            "parameters": {
                "width": width,
                "height": height,
                "num_inference_steps": steps
            }
        })

        if response.status_code == 503:
            return jsonify({
                'error': 'Model loading',
                'message': 'FLUX is warming up — try again in 20–30 seconds.'
            }), 503

        if response.status_code == 401:
            return jsonify({
                'error': 'Invalid HuggingFace token',
                'message': 'Check HF_TOKEN in your .env file.'
            }), 401

        if response.status_code != 200:
            error_msg = f"HuggingFace API error {response.status_code}"
            try:
                error_msg = response.json().get('error', error_msg)
            except Exception:
                pass
            return jsonify({'error': error_msg}), response.status_code

        image_bytes  = response.content
        img_format   = detect_image_format(image_bytes)
        img_base64   = base64.b64encode(image_bytes).decode('utf-8')

        print(f"✓ Done — format: {img_format}, size: {len(image_bytes)//1024}KB")

        return jsonify({
            'success': True,
            'image': img_base64,
            'image_format': img_format,
            'message': 'Image generated successfully'
        })

    except requests.exceptions.Timeout:
        return jsonify({
            'error': 'Request timed out',
            'message': 'Try fewer steps or a smaller image size.'
        }), 504

    except Exception as e:
        print(f"✗ Error: {e}")
        return jsonify({'error': 'Internal server error', 'message': str(e)}), 500


@app.route('/health')
def health():
    return jsonify({
        'status': 'ok',
        'model': 'FLUX.1-schnell',
        'token_set': bool(HF_TOKEN)
    })


# ── EMBEDDED UI ───────────────────────────────────────────────────────────────
# The entire frontend lives here so there are zero file-serving issues.

HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>FLUX Image Generator</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link href="https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=DM+Sans:wght@300;400;500&display=swap" rel="stylesheet">
  <style>
    /* ── RESET & BASE ── */
    *, *::before, *::after { margin: 0; padding: 0; box-sizing: border-box; }

    :root {
      --ink:     #0a0a0f;
      --ink2:    #1c1c28;
      --ink3:    #2e2e40;
      --muted:   #6b6b80;
      --border:  #2a2a38;
      --surface: #13131e;
      --card:    #181824;
      --accent:  #7c6aff;
      --accent2: #a78bfa;
      --glow:    rgba(124,106,255,0.35);
      --green:   #34d399;
      --red:     #f87171;
      --white:   #f0eff8;
      --radius:  14px;
      --radius-lg: 22px;
    }

    html { font-size: 16px; }

    body {
      font-family: 'DM Sans', sans-serif;
      background: #f4f3ff;
      color: var(--white);
      min-height: 100vh;
      display: flex;
      flex-direction: column;
      align-items: center;
      padding: 48px 20px 80px;
      background-image:
        radial-gradient(ellipse 80% 50% at 50% -20%, rgba(124,106,255,0.12) 0%, transparent 70%),
        radial-gradient(ellipse 40% 30% at 80% 80%, rgba(167,139,250,0.08) 0%, transparent 60%);
    }

    /* ── HEADER ── */
    header {
      text-align: center;
      margin-bottom: 52px;
      animation: fadeUp 0.6s ease both;
    }

    .badge {
      display: inline-flex;
      align-items: center;
      gap: 7px;
      background: rgba(124,106,255,0.12);
      border: 1px solid rgba(124,106,255,0.3);
      border-radius: 100px;
      padding: 5px 14px;
      font-size: 0.72rem;
      font-weight: 500;
      color: var(--accent2);
      letter-spacing: 1.5px;
      text-transform: uppercase;
      margin-bottom: 20px;
    }

    .badge::before {
      content: '';
      width: 6px; height: 6px;
      background: var(--green);
      border-radius: 50%;
      box-shadow: 0 0 6px var(--green);
      animation: pulse 2s ease infinite;
    }

    @keyframes pulse {
      0%, 100% { opacity: 1; transform: scale(1); }
      50% { opacity: 0.6; transform: scale(0.85); }
    }

    h1 {
      font-family: 'Syne', sans-serif;
      font-size: clamp(2.4rem, 6vw, 4rem);
      font-weight: 800;
      letter-spacing: -1.5px;
      line-height: 1.05;
      color: #1a1a2e;
      margin-bottom: 14px;
    }

    h1 span {
      background: linear-gradient(120deg, var(--accent), var(--accent2), #e879f9);
      -webkit-background-clip: text;
      -webkit-text-fill-color: transparent;
      background-clip: text;
    }

    .subtitle {
      color: #555570;
      font-size: 1rem;
      font-weight: 300;
      max-width: 400px;
      margin: 0 auto;
      line-height: 1.6;
    }

    /* ── MAIN CARD ── */
    .card {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: var(--radius-lg);
      padding: 36px;
      width: 100%;
      max-width: 780px;
      animation: fadeUp 0.6s 0.1s ease both;
    }

    /* ── PROMPT ── */
    .prompt-wrap {
      position: relative;
      margin-bottom: 24px;
    }

    .prompt-label {
      display: flex;
      align-items: center;
      gap: 8px;
      font-family: 'Syne', sans-serif;
      font-size: 0.78rem;
      font-weight: 700;
      letter-spacing: 1.2px;
      text-transform: uppercase;
      color: var(--muted);
      margin-bottom: 10px;
    }

    .prompt-label svg { opacity: 0.7; }

    textarea {
      width: 100%;
      background: var(--surface);
      border: 1.5px solid var(--border);
      border-radius: var(--radius);
      color: var(--white);
      font-family: 'DM Sans', sans-serif;
      font-size: 0.97rem;
      font-weight: 300;
      line-height: 1.7;
      padding: 16px 18px;
      resize: vertical;
      min-height: 120px;
      transition: border-color 0.25s, box-shadow 0.25s;
      outline: none;
    }

    textarea::placeholder { color: #3d3d55; }

    textarea:focus {
      border-color: var(--accent);
      box-shadow: 0 0 0 3px rgba(124,106,255,0.15);
    }

    /* ── PARAMS GRID ── */
    .params {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 14px;
      margin-bottom: 24px;
    }

    .param-group label {
      display: block;
      font-size: 0.72rem;
      font-weight: 700;
      letter-spacing: 1.2px;
      text-transform: uppercase;
      color: var(--muted);
      margin-bottom: 8px;
    }

    input[type="number"] {
      width: 100%;
      background: var(--surface);
      border: 1.5px solid var(--border);
      border-radius: var(--radius);
      color: var(--white);
      font-family: 'DM Sans', sans-serif;
      font-size: 0.97rem;
      padding: 11px 14px;
      outline: none;
      transition: border-color 0.25s;
    }

    input[type="number"]:focus {
      border-color: var(--accent);
      box-shadow: 0 0 0 3px rgba(124,106,255,0.15);
    }

    /* ── GENERATE BUTTON ── */
    .btn-generate {
      width: 100%;
      padding: 17px;
      background: var(--accent);
      color: #fff;
      border: none;
      border-radius: var(--radius);
      font-family: 'Syne', sans-serif;
      font-size: 1rem;
      font-weight: 700;
      letter-spacing: 0.5px;
      cursor: pointer;
      position: relative;
      overflow: hidden;
      transition: transform 0.2s, box-shadow 0.2s, background 0.2s;
    }

    .btn-generate::after {
      content: '';
      position: absolute;
      inset: 0;
      background: linear-gradient(135deg, rgba(255,255,255,0.12), transparent);
      opacity: 0;
      transition: opacity 0.2s;
    }

    .btn-generate:hover:not(:disabled)::after { opacity: 1; }
    .btn-generate:hover:not(:disabled) {
      transform: translateY(-2px);
      box-shadow: 0 8px 30px var(--glow);
    }

    .btn-generate:active:not(:disabled) { transform: translateY(0); }

    .btn-generate:disabled {
      background: var(--ink3);
      color: var(--muted);
      cursor: not-allowed;
      transform: none;
      box-shadow: none;
    }

    .btn-inner {
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 10px;
    }

    /* ── ALERT ── */
    .alert {
      display: none;
      margin-top: 16px;
      padding: 13px 16px;
      border-radius: var(--radius);
      font-size: 0.9rem;
      font-weight: 400;
      line-height: 1.5;
    }

    .alert.show { display: block; }
    .alert-error  { background: rgba(248,113,113,0.1); border: 1px solid rgba(248,113,113,0.3); color: var(--red); }
    .alert-success{ background: rgba(52,211,153,0.1);  border: 1px solid rgba(52,211,153,0.3);  color: var(--green); }

    /* ── DEBUG LOG ── */
    #debugBox {
      display: none;
      margin-top: 14px;
      padding: 12px 14px;
      background: #08080f;
      border: 1px solid #1e1e2e;
      border-radius: var(--radius);
      font-family: 'Courier New', monospace;
      font-size: 11.5px;
      color: #6ee7b7;
      white-space: pre-wrap;
      word-break: break-all;
      max-height: 160px;
      overflow-y: auto;
    }

    /* ── RESULT ── */
    .result {
      display: none;
      margin-top: 28px;
      animation: fadeUp 0.4s ease both;
    }

    .result.show { display: block; }

    /* Loading */
    .loading {
      display: none;
      text-align: center;
      padding: 56px 20px;
    }

    .loading.show { display: block; }

    .spinner-ring {
      width: 52px; height: 52px;
      margin: 0 auto 20px;
      border-radius: 50%;
      border: 3px solid var(--border);
      border-top-color: var(--accent);
      animation: spin 0.85s linear infinite;
    }

    @keyframes spin { to { transform: rotate(360deg); } }

    .loading p {
      color: var(--muted);
      font-size: 0.92rem;
      font-weight: 300;
    }

    .loading p strong {
      color: var(--accent2);
      font-weight: 500;
    }

    /* Image output */
    .img-result { display: none; }
    .img-result.show { display: block; }

    .img-result img {
      width: 100%;
      border-radius: var(--radius);
      display: block;
      box-shadow: 0 20px 60px rgba(0,0,0,0.5);
    }

    .img-actions {
      display: flex;
      gap: 12px;
      margin-top: 16px;
      flex-wrap: wrap;
    }

    .btn-action {
      flex: 1;
      min-width: 130px;
      padding: 12px 20px;
      background: var(--surface);
      border: 1.5px solid var(--border);
      border-radius: var(--radius);
      color: var(--white);
      font-family: 'DM Sans', sans-serif;
      font-size: 0.9rem;
      font-weight: 500;
      cursor: pointer;
      transition: all 0.2s;
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 8px;
    }

    .btn-action:hover {
      border-color: var(--accent);
      color: var(--accent2);
      background: rgba(124,106,255,0.08);
    }

    /* ── EXAMPLES ── */
    .examples {
      margin-top: 28px;
      width: 100%;
      max-width: 780px;
      animation: fadeUp 0.6s 0.2s ease both;
    }

    .examples-label {
      font-size: 0.72rem;
      font-weight: 700;
      letter-spacing: 1.2px;
      text-transform: uppercase;
      color: var(--muted);
      margin-bottom: 12px;
    }

    .chips {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
    }

    .chip {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 100px;
      padding: 7px 15px;
      font-size: 0.82rem;
      color: #9090aa;
      cursor: pointer;
      transition: all 0.2s;
      white-space: nowrap;
    }

    .chip:hover {
      border-color: var(--accent);
      color: var(--accent2);
      background: rgba(124,106,255,0.08);
    }

    /* ── ANIMATIONS ── */
    @keyframes fadeUp {
      from { opacity: 0; transform: translateY(18px); }
      to   { opacity: 1; transform: translateY(0); }
    }

    /* ── SPINNER BTN ── */
    .spin-sm {
      width: 16px; height: 16px;
      border: 2px solid rgba(255,255,255,0.3);
      border-top-color: #fff;
      border-radius: 50%;
      animation: spin 0.7s linear infinite;
      flex-shrink: 0;
    }

    /* ── RESPONSIVE ── */
    @media (max-width: 560px) {
      .card { padding: 24px 18px; }
      .params { grid-template-columns: 1fr; }
      h1 { font-size: 2rem; }
    }
  </style>
</head>
<body>

  <header>
    <div class="badge">FLUX.1-schnell · HuggingFace</div>
    <h1>Generate with<br><span>FLUX</span></h1>
    <p class="subtitle">Text-to-image powered by Black Forest Labs' state-of-the-art diffusion model</p>
  </header>

  <div class="card">
    <!-- Prompt -->
    <div class="prompt-wrap">
      <div class="prompt-label">
        <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M12 20h9"/><path d="M16.5 3.5a2.121 2.121 0 013 3L7 19l-4 1 1-4L16.5 3.5z"/></svg>
        Prompt
      </div>
      <textarea id="prompt" placeholder="A cinematic portrait of an astronaut floating through a neon-lit asteroid field, ultra-detailed, volumetric lighting, 8K..."></textarea>
    </div>

    <!-- Params -->
    <div class="params">
      <div class="param-group">
        <label>Width (px)</label>
        <input type="number" id="width" value="1024" min="256" max="2048" step="64">
      </div>
      <div class="param-group">
        <label>Height (px)</label>
        <input type="number" id="height" value="1024" min="256" max="2048" step="64">
      </div>
      <div class="param-group">
        <label>Steps</label>
        <input type="number" id="steps" value="28" min="1" max="50">
      </div>
    </div>

    <!-- Button -->
    <button id="generateBtn" class="btn-generate">
      <span class="btn-inner">
        <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>
        Generate Image
      </span>
    </button>

    <!-- Alert -->
    <div id="alert" class="alert"></div>

    <!-- Debug log -->
    <div id="debugBox"></div>

    <!-- Result -->
    <div id="result" class="result">
      <div id="loading" class="loading">
        <div class="spinner-ring"></div>
        <p>Creating your image — <strong>30–90 seconds</strong> depending on steps</p>
      </div>
      <div id="imgResult" class="img-result">
        <img id="generatedImg" alt="Generated image">
        <div class="img-actions">
          <button id="downloadBtn" class="btn-action">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
            Download
          </button>
          <button id="newBtn" class="btn-action">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><polyline points="1 4 1 10 7 10"/><path d="M3.51 15a9 9 0 102.13-9.36L1 10"/></svg>
            Generate New
          </button>
        </div>
      </div>
    </div>
  </div>

  <!-- Example prompts -->
  <div class="examples">
    <div class="examples-label">Try an example</div>
    <div class="chips" id="chips"></div>
  </div>

  <script>
    // ── CONFIG ──────────────────────────────────────────────────────────────
    const API = 'http://localhost:5000/generate';

    const EXAMPLES = [
      'A futuristic city at sunset with flying cars and neon reflections',
      'Portrait of a samurai in cherry blossom rain, oil painting style',
      'Deep ocean bioluminescent creatures, ultra HD macro photography',
      'Ancient library with floating books and golden light rays',
      'Snow leopard in a blizzard, National Geographic style',
    ];

    // ── ELEMENTS ────────────────────────────────────────────────────────────
    const $  = id => document.getElementById(id);
    const promptEl   = $('prompt');
    const widthEl    = $('width');
    const heightEl   = $('height');
    const stepsEl    = $('steps');
    const genBtn     = $('generateBtn');
    const alertEl    = $('alert');
    const debugEl    = $('debugBox');
    const resultEl   = $('result');
    const loadingEl  = $('loading');
    const imgResult  = $('imgResult');
    const img        = $('generatedImg');
    const dlBtn      = $('downloadBtn');
    const newBtn     = $('newBtn');

    // ── DEBUG ────────────────────────────────────────────────────────────────
    function log(msg) {
      console.log('[FLUX]', msg);
      debugEl.style.display = 'block';
      debugEl.textContent += msg + '\\n';
      debugEl.scrollTop = debugEl.scrollHeight;
    }

    // ── ALERT ────────────────────────────────────────────────────────────────
    function alert_(msg, type) {
      alertEl.textContent = msg;
      alertEl.className = 'alert alert-' + type + ' show';
      if (type === 'success') setTimeout(() => alertEl.classList.remove('show'), 6000);
    }

    // ── LOADING STATE ────────────────────────────────────────────────────────
    function setLoading(on) {
      if (on) {
        resultEl.classList.add('show');
        loadingEl.classList.add('show');
      } else {
        loadingEl.classList.remove('show');
        // Only hide resultEl if image isn't showing
        if (!imgResult.classList.contains('show')) {
          resultEl.classList.remove('show');
        }
      }
      genBtn.disabled = on;
      genBtn.querySelector('.btn-inner').innerHTML = on
        ? '<div class="spin-sm"></div> Generating...'
        : '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg> Generate Image';
    }

    // ── GENERATE ────────────────────────────────────────────────────────────
    genBtn.addEventListener('click', async () => {
      const prompt = promptEl.value.trim();
      if (!prompt) { alert_('Please enter a prompt.', 'error'); return; }

      debugEl.textContent = '';
      imgResult.classList.remove('show');
      alertEl.classList.remove('show');
      setLoading(true);

      log('Prompt: ' + prompt.slice(0, 80));
      log('POST → ' + API);

      try {
        const res = await fetch(API, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            prompt,
            width:  parseInt(widthEl.value)  || 1024,
            height: parseInt(heightEl.value) || 1024,
            steps:  parseInt(stepsEl.value)  || 28,
          })
        });

        log('Status: ' + res.status);
        const data = await res.json();
        log('Keys: ' + Object.keys(data).join(', '));

        if (!res.ok) throw new Error(data.error || 'Server error ' + res.status);
        if (!data.image && !data.image_url) throw new Error('No image in response');

        const fmt = data.image_format || 'jpeg';
        log('Format: ' + fmt);
        const url = data.image_url || ('data:image/' + fmt + ';base64,' + data.image);
        log('URL length: ' + url.length);

        img.onload = () => {
          log('Rendered — width=' + img.naturalWidth + 'px');
          loadingEl.classList.remove('show');
          imgResult.classList.add('show');
          resultEl.classList.add('show');
          img.dataset.url = url;
          alert_('Image generated! ✦', 'success');
        };

        img.onerror = () => {
          log('Render failed, trying alternate format...');
          img.src = 'data:image/' + (fmt === 'jpeg' ? 'png' : 'jpeg') + ';base64,' + data.image;
        };

        img.src = url;

        // Already cached
        if (img.complete && img.naturalWidth > 0) {
          loadingEl.classList.remove('show');
          imgResult.classList.add('show');
          resultEl.classList.add('show');
        }

      } catch (err) {
        log('ERROR: ' + err.message);
        let msg = err.message;
        if (/fetch|connection refused|networkerror/i.test(msg)) {
          msg = '🔌 Cannot reach http://localhost:5000 — make sure app.py is running.';
        }
        alert_(msg, 'error');
        resultEl.classList.remove('show');
      } finally {
        setLoading(false);
      }
    });

    // ── DOWNLOAD ────────────────────────────────────────────────────────────
    dlBtn.addEventListener('click', () => {
      const url = img.dataset.url;
      if (!url) return;
      const a = document.createElement('a');
      a.href = url;
      a.download = 'flux-' + Date.now() + '.jpg';
      a.click();
      alert_('Saved! ✦', 'success');
    });

    newBtn.addEventListener('click', () => {
      imgResult.classList.remove('show');
      resultEl.classList.remove('show');
      alertEl.classList.remove('show');
      debugEl.textContent = '';
      debugEl.style.display = 'none';
      promptEl.focus();
    });

    // Ctrl/Cmd+Enter to generate
    promptEl.addEventListener('keydown', e => {
      if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') genBtn.click();
    });

    // ── EXAMPLE CHIPS ───────────────────────────────────────────────────────
    const chipsEl = $('chips');
    EXAMPLES.forEach(ex => {
      const chip = document.createElement('button');
      chip.className = 'chip';
      chip.textContent = ex;
      chip.addEventListener('click', () => {
        promptEl.value = ex;
        promptEl.focus();
      });
      chipsEl.appendChild(chip);
    });

    log('Ready — open via http://localhost:5000');
  </script>
</body>
</html>"""


# ── STARTUP ───────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    print("\n" + "=" * 60)
    print("  FLUX IMAGE GENERATOR")
    print("=" * 60)
    print("  URL   : http://localhost:5000")
    print("  Model : black-forest-labs/FLUX.1-schnell")
    print("=" * 60)

    if not HF_TOKEN:
        print("\n  ⚠  HF_TOKEN not set!")
        print("  1. Get token : https://huggingface.co/settings/tokens")
        print("  2. Create    : .env  →  HF_TOKEN=hf_xxxxxxxxxxxx")
        print("  3. Restart   : python app.py\n")
    else:
        print(f"\n  ✓ Token loaded ({HF_TOKEN[:8]}...)")
        print("  ✓ Ready — open http://localhost:5000\n")

    print("=" * 60 + "\n")
    app.run(host='0.0.0.0', port=5000, debug=True)
