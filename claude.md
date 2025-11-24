# PII Shield - Project Documentation

## Overview

PII Shield is a privacy-focused application that detects and anonymizes Personally Identifiable Information (PII) in text. It consists of two main components:

1. **Python Backend** (`PII SHEILD/`) - Desktop GUI + Flask API server
2. **Chrome Extension** (`pii-shield-chrome-extension/`) - Browser integration

The system uses GLiNER (Generalist and Lightweight Named Entity Recognition) AI model combined with regex patterns for multi-layer PII detection.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      User Interfaces                         │
├─────────────────────────┬───────────────────────────────────┤
│   Desktop GUI (Tkinter) │   Chrome Extension (Side Panel)   │
│   gui.py                │   side-panel/                      │
└─────────────┬───────────┴───────────────┬───────────────────┘
              │                           │
              ▼                           ▼
┌─────────────────────────────────────────────────────────────┐
│                   Flask API Server                           │
│                   api_server.py:5001                         │
└─────────────────────────────┬───────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                AdvancedModelHandler                          │
│                model_handler.py                              │
│  ┌─────────────┬─────────────────┬────────────────────┐     │
│  │ GLiNER AI   │  Regex Patterns │  Context Detection │     │
│  │ (Primary)   │  (High Conf.)   │  (Keyword-based)   │     │
│  └─────────────┴─────────────────┴────────────────────┘     │
└─────────────────────────────────────────────────────────────┘
```

---

## Directory Structure

```
Vivek PII Extension/
├── PII SHEILD/                    # Python Backend
│   ├── main.py                    # Entry point - launches GUI + API
│   ├── gui.py                     # Tkinter desktop GUI
│   ├── api_server.py              # Flask REST API (port 5001)
│   ├── model_handler.py           # Core PII detection logic
│   ├── config.py                  # Configuration and PII labels
│   ├── sessions.json              # Persistent session storage
│   ├── requirements.txt           # Python dependencies
│   ├── Run PII Shield.command     # macOS launcher script
│   ├── setup_mac.sh               # macOS setup script
│   └── venv/                      # Python virtual environment
│
├── pii-shield-chrome-extension/   # Chrome Extension
│   ├── manifest.json              # Extension manifest (v3)
│   ├── background/
│   │   └── background.js          # Service worker
│   ├── content/
│   │   ├── content.js             # DOM manipulation
│   │   └── content.css            # Highlight styles
│   ├── side-panel/
│   │   ├── side-panel.html        # Main extension UI
│   │   ├── side-panel.js          # UI logic & API calls
│   │   └── side-panel.css         # Panel styling
│   ├── popup/                     # Browser action popup
│   ├── options/                   # Extension settings
│   └── icons/                     # Extension icons
│
└── claude.md                      # This file
```

---

## Key Components

### 1. Model Handler (`model_handler.py`)

The `AdvancedModelHandler` class provides:

- **Multi-layer PII detection**: AI (GLiNER) + Regex + Context-based
- **Session management**: Stores anonymization mappings for later restoration
- **Smart restore**: Handles case variations and modified LLM outputs
- **Device acceleration**: Supports CUDA, Apple Silicon (MPS), and CPU

**Detected PII Types:**
- Personal: person, email, phone, address
- Financial: credit card, bank account, routing number, IFSC, IBAN
- Government IDs: SSN, passport, Aadhaar, PAN, voter ID
- Medical: date of birth, medical record numbers
- Digital: IP address, MAC address, URLs

### 2. API Server (`api_server.py`)

REST API endpoints on `http://localhost:5001`:

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/health` | GET | Health check |
| `/api/detect-pii` | POST | Detect/anonymize PII |
| `/api/restore` | POST | Restore PII from session |
| `/api/restore-llm` | POST | Smart LLM output restoration |
| `/api/sessions` | GET | List active sessions |
| `/api/status` | GET | Model status |
| `/api/info` | GET | API information |

### 3. Desktop GUI (`gui.py`)

Tkinter-based desktop application (v5.0) with:
- Text input area with placeholder text
- Detect, Anonymize, Restore, Copy, Clear buttons
- Real-time connection status with colored indicators
- Character/word count
- Comprehensive debug logging

**Fixed in v5.0**: Uses TTK widgets with 'clam' theme instead of 'aqua' to properly render custom colors on macOS. The 'clam' theme respects foreground/background color settings unlike the native 'aqua' theme.

### 4. Chrome Extension

- **Side Panel**: Primary UI for anonymization workflow
- **Content Script**: Highlights PII on web pages
- **Background Worker**: Manages extension lifecycle
- **Local Fallback**: Works offline with regex-only detection

---

## Running the Application

### Quick Start (macOS)
```bash
# Double-click or run:
./PII\ SHEILD/Run\ PII\ Shield.command
```

### Manual Start
```bash
cd "PII SHEILD"
source venv/bin/activate
python main.py
```

### Chrome Extension
1. Open `chrome://extensions/`
2. Enable "Developer mode"
3. Click "Load unpacked"
4. Select `pii-shield-chrome-extension/` folder

---

## API Usage Examples

### Detect PII
```bash
curl -X POST http://localhost:5001/api/detect-pii \
  -H "Content-Type: application/json" \
  -d '{"text": "Contact John at john@example.com", "action": "detect"}'
```

### Anonymize with Session
```bash
curl -X POST http://localhost:5001/api/detect-pii \
  -H "Content-Type: application/json" \
  -d '{"text": "My SSN is 123-45-6789", "action": "anonymize", "create_session": true}'
```

### Restore from LLM Output
```bash
curl -X POST http://localhost:5001/api/restore-llm \
  -H "Content-Type: application/json" \
  -d '{"session_id": "uuid-here", "llm_output": "The [SSN_1] was processed"}'
```

---

## Debug Logging

### Enabling Debug Mode

**Backend (Python):**
- All logs output to console with timestamps: `[HH:MM:SS] [PII_GUI] [LEVEL] message`
- File logging: `gui_debug.log` created in the PII SHEILD directory
- Log levels: DEBUG, INFO, WARNING, ERROR

**Chrome Extension:**
- Open DevTools (F12) in the side panel
- All logs appear in console with color-coded categories
- Set `DEBUG = false` in `side-panel.js` to disable in production

### Log Categories

**GUI:**
- `INIT` - Initialization steps
- `UI` - UI updates
- `MODEL` - Model loading
- `DETECT`, `ANONYMIZE`, `RESTORE` - Actions

**Chrome Extension:**
- `INIT`, `DOM` - Initialization
- `CONNECTION` - API connectivity
- `ANONYMIZE`, `RESTORE` - Processing
- `LOCAL_DETECT`, `LOCAL_RESTORE` - Fallback mode

---

## Known Issues & TODOs

### Fixed Issues
1. **API Endpoint Mismatch**: Added `/api/restore-llm` endpoint
2. **GUI Rendering**: Rewrote GUI using standard Tk widgets with explicit colors

### Improvements Needed
1. **Session Cleanup**: Add automatic cleanup of old sessions
2. **Tests**: Expand test coverage for edge cases (Unicode, emojis, RTL text)
3. **Chrome Extension CSP**: Add Content Security Policy header

---

## Dependencies

### Python (requirements.txt)
```
gliner>=0.1.12
torch>=2.0.0
transformers>=4.30.0
numpy>=1.24.0
huggingface-hub>=0.16.0
onnxruntime>=1.14.0
flask>=2.0.0
flask-cors>=3.0.0
```

### Chrome Extension
- Manifest V3
- Chrome 114+

---

## Development Notes

### Adding New PII Types

1. Add regex pattern in `model_handler.py` → `_build_patterns()`
2. Add contextual keywords in `_build_contextual_keywords()`
3. Add label to `config.py` → `PII_LABELS`
4. Update Chrome extension's `detectLocalPII()` in `side-panel.js`

### Session Storage

Sessions are stored in `sessions.json` with structure:
```json
{
  "session_id": {
    "session_id": "uuid",
    "timestamp": "ISO-8601",
    "original_text": "...",
    "anonymized_text": "...",
    "replacement_map": {"[EMAIL_1]": "john@example.com"},
    "entities": [...],
    "entity_count": 5
  }
}
```

---

## Workflow

### LLM Privacy Workflow
1. User pastes sensitive text
2. Click **Anonymize** → PII replaced with `[TYPE_N]` placeholders
3. Copy anonymized text to ChatGPT/Claude
4. Get AI response (still contains placeholders)
5. Paste AI response back
6. Click **Restore** → Original PII values restored

### Placeholder Format
```
[EMAIL_1], [SSN_1], [PHONE_1], [CREDIT_CARD_1], etc.
```

---

## Contact

For issues or contributions, see the project repository.
