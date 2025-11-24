"""
PII Shield GUI v6.0 - Web-based Interface
Uses Flask to serve a web UI that opens in the default browser
Works reliably on all platforms including macOS
"""

import threading
import webbrowser
import time
import logging
import sys
import platform
import os
from flask import Flask, render_template_string, jsonify, request

# ============================================
# LOGGING
# ============================================

logger = logging.getLogger('PII_GUI')
logger.setLevel(logging.DEBUG)
handler = logging.StreamHandler(sys.stdout)
handler.setFormatter(logging.Formatter('[%(asctime)s] [%(name)s] [%(levelname)s] %(message)s', datefmt='%H:%M:%S'))
logger.addHandler(handler)

try:
    fh = logging.FileHandler('gui_debug.log', mode='w')
    fh.setFormatter(logging.Formatter('[%(asctime)s] [%(levelname)s] %(message)s', datefmt='%H:%M:%S'))
    logger.addHandler(fh)
except:
    pass

log = logger.info
debug = logger.debug

# ============================================
# IMPORT MODEL
# ============================================

log("=" * 50)
log("PII Shield GUI v6.0 - Web Interface")
log(f"Platform: {platform.system()}")
log("=" * 50)

try:
    from model_handler import AdvancedModelHandler as ModelHandler
    log("Using AdvancedModelHandler")
except ImportError:
    from model_handler import ModelHandler
    log("Using ModelHandler")

# ============================================
# WEB GUI
# ============================================

app = Flask(__name__)
app.secret_key = 'pii-shield-gui-secret'

# Global state
model_handler = None
is_model_loaded = False
current_session = {
    'replacement_map': {},
    'session_id': None
}

HTML_TEMPLATE = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>PII Shield Pro</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }

        .container {
            max-width: 900px;
            margin: 0 auto;
            background: white;
            border-radius: 16px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
            overflow: hidden;
        }

        .header {
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
            color: white;
            padding: 24px 30px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }

        .header h1 {
            font-size: 24px;
            font-weight: 600;
        }

        .header h1 span {
            font-size: 12px;
            background: rgba(255,255,255,0.2);
            padding: 4px 8px;
            border-radius: 4px;
            margin-left: 10px;
        }

        .model-status {
            display: flex;
            align-items: center;
            gap: 8px;
            font-size: 14px;
        }

        .status-dot {
            width: 10px;
            height: 10px;
            border-radius: 50%;
            background: #ffc107;
        }

        .status-dot.ready { background: #4caf50; }
        .status-dot.error { background: #f44336; }

        .status-bar {
            background: #f8f9fa;
            padding: 12px 30px;
            border-bottom: 1px solid #e9ecef;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }

        .status-text {
            display: flex;
            align-items: center;
            gap: 8px;
            color: #495057;
        }

        .status-icon {
            font-size: 18px;
        }

        .char-count {
            color: #6c757d;
            font-size: 13px;
        }

        .content {
            padding: 30px;
        }

        .state-label {
            font-size: 14px;
            color: #495057;
            margin-bottom: 8px;
            font-weight: 500;
        }

        .text-area {
            width: 100%;
            min-height: 300px;
            padding: 16px;
            border: 2px solid #e9ecef;
            border-radius: 8px;
            font-family: 'Menlo', 'Monaco', monospace;
            font-size: 14px;
            line-height: 1.6;
            resize: vertical;
            transition: border-color 0.2s;
        }

        .text-area:focus {
            outline: none;
            border-color: #667eea;
        }

        .text-area.anonymized {
            color: #0066cc;
            background: #f0f7ff;
        }

        .text-area.restored {
            color: #28a745;
            background: #f0fff4;
        }

        .help-text {
            margin-top: 12px;
            padding: 12px 16px;
            background: #e7f3ff;
            border-radius: 6px;
            color: #0066cc;
            font-size: 13px;
        }

        .buttons {
            display: flex;
            gap: 10px;
            margin-top: 20px;
            flex-wrap: wrap;
        }

        .btn {
            padding: 12px 24px;
            border: none;
            border-radius: 8px;
            font-size: 14px;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.2s;
            display: flex;
            align-items: center;
            gap: 8px;
        }

        .btn:disabled {
            opacity: 0.5;
            cursor: not-allowed;
        }

        .btn-detect {
            background: #17a2b8;
            color: white;
        }

        .btn-detect:hover:not(:disabled) {
            background: #138496;
        }

        .btn-anonymize {
            background: #667eea;
            color: white;
        }

        .btn-anonymize:hover:not(:disabled) {
            background: #5a6fd6;
        }

        .btn-restore {
            background: #28a745;
            color: white;
        }

        .btn-restore:hover:not(:disabled) {
            background: #218838;
        }

        .btn-copy {
            background: #6c757d;
            color: white;
        }

        .btn-copy:hover:not(:disabled) {
            background: #5a6268;
        }

        .btn-clear {
            background: #dc3545;
            color: white;
        }

        .btn-clear:hover:not(:disabled) {
            background: #c82333;
        }

        .footer {
            background: #f8f9fa;
            padding: 16px 30px;
            text-align: center;
            color: #6c757d;
            font-size: 13px;
            border-top: 1px solid #e9ecef;
        }

        .footer span {
            margin-right: 8px;
        }

        .loading {
            display: none;
            position: fixed;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background: rgba(0,0,0,0.5);
            justify-content: center;
            align-items: center;
            z-index: 1000;
        }

        .loading.active {
            display: flex;
        }

        .spinner {
            width: 50px;
            height: 50px;
            border: 4px solid #f3f3f3;
            border-top: 4px solid #667eea;
            border-radius: 50%;
            animation: spin 1s linear infinite;
        }

        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>PII Shield Pro <span>v6.0</span></h1>
            <div class="model-status">
                <div class="status-dot" id="modelDot"></div>
                <span id="modelStatus">Loading...</span>
            </div>
        </div>

        <div class="status-bar">
            <div class="status-text">
                <span class="status-icon" id="statusIcon">●</span>
                <span id="statusText">Initializing...</span>
            </div>
            <div class="char-count" id="charCount">0 chars | 0 words</div>
        </div>

        <div class="content">
            <div class="state-label" id="stateLabel">📝 Original Text</div>
            <textarea class="text-area" id="textArea" placeholder="Paste text with PII here (emails, phones, SSN, etc.)..."></textarea>
            <div class="help-text" id="helpText">
                Workflow: Paste → Anonymize → Copy to LLM → Paste response → Restore
            </div>

            <div class="buttons">
                <button class="btn btn-detect" id="btnDetect" disabled onclick="detect()">
                    🔍 Detect
                </button>
                <button class="btn btn-anonymize" id="btnAnonymize" disabled onclick="anonymize()">
                    🔒 Anonymize
                </button>
                <button class="btn btn-restore" id="btnRestore" disabled onclick="restore()">
                    🔓 Restore
                </button>
                <button class="btn btn-copy" id="btnCopy" onclick="copyText()">
                    📋 Copy
                </button>
                <button class="btn btn-clear" id="btnClear" onclick="clearText()">
                    🗑 Clear
                </button>
            </div>
        </div>

        <div class="footer">
            <span>🔒</span> All processing is local - your data never leaves this device
        </div>
    </div>

    <div class="loading" id="loading">
        <div class="spinner"></div>
    </div>

    <script>
        const textArea = document.getElementById('textArea');
        const charCount = document.getElementById('charCount');
        const statusText = document.getElementById('statusText');
        const statusIcon = document.getElementById('statusIcon');
        const modelStatus = document.getElementById('modelStatus');
        const modelDot = document.getElementById('modelDot');
        const stateLabel = document.getElementById('stateLabel');
        const helpText = document.getElementById('helpText');
        const btnDetect = document.getElementById('btnDetect');
        const btnAnonymize = document.getElementById('btnAnonymize');
        const btnRestore = document.getElementById('btnRestore');
        const loading = document.getElementById('loading');

        let isModelReady = false;

        // Update character count
        textArea.addEventListener('input', () => {
            const text = textArea.value;
            const chars = text.length;
            const words = text.trim() ? text.trim().split(/\\s+/).length : 0;
            charCount.textContent = `${chars} chars | ${words} words`;

            if (isModelReady) {
                btnDetect.disabled = chars < 3;
                btnAnonymize.disabled = chars < 3;
            }
        });

        // Check model status
        async function checkModel() {
            try {
                const res = await fetch('/gui/status');
                const data = await res.json();

                if (data.model_loaded) {
                    isModelReady = true;
                    modelStatus.textContent = 'Ready ✓';
                    modelDot.classList.add('ready');
                    statusText.textContent = 'Ready to analyze';
                    statusIcon.style.color = '#28a745';

                    const text = textArea.value;
                    btnDetect.disabled = text.length < 3;
                    btnAnonymize.disabled = text.length < 3;
                } else {
                    setTimeout(checkModel, 1000);
                }
            } catch (e) {
                setTimeout(checkModel, 1000);
            }
        }

        async function detect() {
            const text = textArea.value;
            if (!text) return;

            loading.classList.add('active');
            statusText.textContent = 'Detecting PII...';

            try {
                const res = await fetch('/gui/detect', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({text})
                });
                const data = await res.json();

                if (data.status === 'success') {
                    statusText.textContent = `Found ${data.count} PII items (${data.types} types)`;
                    helpText.textContent = `Found ${data.count} PII items across ${data.types} categories`;
                } else {
                    throw new Error(data.error);
                }
            } catch (e) {
                statusText.textContent = 'Detection failed';
                statusIcon.style.color = '#dc3545';
                alert('Error: ' + e.message);
            } finally {
                loading.classList.remove('active');
            }
        }

        async function anonymize() {
            const text = textArea.value;
            if (!text) return;

            loading.classList.add('active');
            statusText.textContent = 'Anonymizing...';

            try {
                const res = await fetch('/gui/anonymize', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({text})
                });
                const data = await res.json();

                if (data.status === 'success') {
                    textArea.value = data.anonymized_text;
                    textArea.classList.add('anonymized');
                    textArea.classList.remove('restored');
                    stateLabel.textContent = '🔒 Anonymized';
                    btnRestore.disabled = false;
                    btnAnonymize.disabled = true;
                    statusText.textContent = `Created ${data.count} placeholders`;
                    helpText.textContent = `✅ ${data.count} placeholders. Copy to LLM, paste response, click Restore.`;

                    // Trigger input event to update char count
                    textArea.dispatchEvent(new Event('input'));
                } else {
                    throw new Error(data.error);
                }
            } catch (e) {
                statusText.textContent = 'Anonymization failed';
                statusIcon.style.color = '#dc3545';
                alert('Error: ' + e.message);
            } finally {
                loading.classList.remove('active');
            }
        }

        async function restore() {
            const text = textArea.value;

            loading.classList.add('active');
            statusText.textContent = 'Restoring...';

            try {
                const res = await fetch('/gui/restore', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({text})
                });
                const data = await res.json();

                if (data.status === 'success') {
                    textArea.value = data.restored_text;
                    textArea.classList.remove('anonymized');
                    textArea.classList.add('restored');
                    stateLabel.textContent = '📝 Restored';
                    btnRestore.disabled = true;
                    btnAnonymize.disabled = false;
                    statusText.textContent = `Restored ${data.restored}/${data.total}`;
                    helpText.textContent = `✅ Restored ${data.restored} of ${data.total} placeholders`;

                    textArea.dispatchEvent(new Event('input'));
                } else {
                    throw new Error(data.error);
                }
            } catch (e) {
                statusText.textContent = 'Restore failed';
                statusIcon.style.color = '#dc3545';
                alert('Error: ' + e.message);
            } finally {
                loading.classList.remove('active');
            }
        }

        function copyText() {
            const text = textArea.value;
            if (!text) {
                alert('Nothing to copy');
                return;
            }

            navigator.clipboard.writeText(text).then(() => {
                const btn = document.getElementById('btnCopy');
                btn.textContent = '✓ Copied!';
                statusText.textContent = `Copied ${text.length} characters`;
                setTimeout(() => {
                    btn.innerHTML = '📋 Copy';
                }, 1500);
            });
        }

        function clearText() {
            textArea.value = '';
            textArea.classList.remove('anonymized', 'restored');
            stateLabel.textContent = '📝 Original Text';
            helpText.textContent = 'Workflow: Paste → Anonymize → Copy to LLM → Paste response → Restore';
            btnDetect.disabled = true;
            btnAnonymize.disabled = true;
            btnRestore.disabled = true;
            statusText.textContent = 'Cleared';
            charCount.textContent = '0 chars | 0 words';

            fetch('/gui/clear', {method: 'POST'});
        }

        // Start checking model status
        checkModel();
    </script>
</body>
</html>
'''

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route('/gui/status')
def gui_status():
    return jsonify({
        'model_loaded': is_model_loaded,
        'session_active': current_session['session_id'] is not None
    })

@app.route('/gui/detect', methods=['POST'])
def gui_detect():
    global model_handler
    try:
        data = request.get_json()
        text = data.get('text', '')

        entities = model_handler.detect_pii(text)
        types = len(set(e['label'] for e in entities))

        log(f"Detected {len(entities)} entities of {types} types")

        return jsonify({
            'status': 'success',
            'count': len(entities),
            'types': types,
            'entities': entities
        })
    except Exception as e:
        logger.exception("Detection failed")
        return jsonify({'status': 'error', 'error': str(e)})

@app.route('/gui/anonymize', methods=['POST'])
def gui_anonymize():
    global model_handler, current_session
    try:
        data = request.get_json()
        text = data.get('text', '')

        result = model_handler.process_pii(text, action='anonymize', create_session=True)

        if result['status'] != 'success':
            raise Exception(result.get('error', 'Anonymization failed'))

        current_session['replacement_map'] = result.get('replacement_map', {})
        current_session['session_id'] = result.get('session_id')

        count = len(current_session['replacement_map'])
        log(f"Anonymized: {count} replacements")

        return jsonify({
            'status': 'success',
            'anonymized_text': result['anonymized_text'],
            'count': count
        })
    except Exception as e:
        logger.exception("Anonymization failed")
        return jsonify({'status': 'error', 'error': str(e)})

@app.route('/gui/restore', methods=['POST'])
def gui_restore():
    global model_handler, current_session
    try:
        data = request.get_json()
        text = data.get('text', '')

        if not current_session['replacement_map']:
            return jsonify({'status': 'error', 'error': 'No anonymization data. Anonymize first.'})

        restored, stats = model_handler._smart_restore(text, current_session['replacement_map'])

        log(f"Restored: {stats['restored']}/{stats['total']}")

        return jsonify({
            'status': 'success',
            'restored_text': restored,
            'restored': stats['restored'],
            'total': stats['total']
        })
    except Exception as e:
        logger.exception("Restore failed")
        return jsonify({'status': 'error', 'error': str(e)})

@app.route('/gui/clear', methods=['POST'])
def gui_clear():
    global current_session
    current_session = {'replacement_map': {}, 'session_id': None}
    log("Session cleared")
    return jsonify({'status': 'success'})


class ModernPIIDetectorGUI:
    """Web-based GUI wrapper for compatibility with main.py"""

    def __init__(self, root=None):
        global model_handler, is_model_loaded

        log("Initializing Web GUI...")

        # Initialize model handler
        model_handler = ModelHandler()

        # Load model in background
        self._load_model_async()

        # Start Flask in background and open browser
        self.flask_thread = threading.Thread(target=self._run_flask, daemon=True)
        self.flask_thread.start()

        # Wait a moment for server to start
        time.sleep(1)

        # Open browser
        webbrowser.open('http://127.0.0.1:5002')
        log("Browser opened to http://127.0.0.1:5002")

        # If root is provided (Tk), hide it and keep running
        if root:
            root.withdraw()  # Hide the Tk window
            self._check_browser_closed(root)

    def _run_flask(self):
        log("Starting web GUI on http://127.0.0.1:5002")
        app.run(host='127.0.0.1', port=5002, debug=False, use_reloader=False, threaded=True)

    def _load_model_async(self):
        global model_handler, is_model_loaded

        def load():
            global is_model_loaded
            try:
                log("Loading AI model...")
                model_handler.load_model("urchade/gliner_small-v2.1")
                is_model_loaded = True
                log("Model ready")
            except Exception as e:
                logger.exception("Model failed to load")

        threading.Thread(target=load, daemon=True).start()

    def _check_browser_closed(self, root):
        """Keep the app running"""
        root.after(1000, lambda: self._check_browser_closed(root))


def main():
    log("Starting Web GUI...")

    # Create a minimal Tk root just to keep the process alive
    import tkinter as tk
    root = tk.Tk()
    root.title("PII Shield - Close to Exit")
    root.geometry("300x100")

    # Add a label
    label = tk.Label(root, text="PII Shield is running in your browser.\nClose this window to exit.",
                    font=('Helvetica', 12), pady=20)
    label.pack()

    # Initialize GUI
    gui = ModernPIIDetectorGUI(root)

    log("Web GUI running at http://127.0.0.1:5002")
    root.mainloop()
    log("Closed")


if __name__ == "__main__":
    main()
