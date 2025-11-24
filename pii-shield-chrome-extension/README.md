# 🛡️ PII Shield Chrome Extension

A lightweight Chrome extension for detecting and anonymizing Personally Identifiable Information (PII) using your local desktop application powered by GLiNER AI model.

## Features

### 🔍 Core Detection

- **Multiple PII Types**: Names, emails, phones, addresses, SSNs, credit cards, and more
- **Hybrid Detection**: Combines AI with pattern matching (regex)
- **Configurable Presets**: Quick-select detection profiles
- **Visual Highlighting**: Highlight found PII directly on web pages

### 🔒 Privacy-First

- ✅ **100% Local Processing** - All analysis happens on your machine
- ✅ **No Cloud Services** - No external API calls
- ✅ **Full Offline** - Works without internet connection
- ✅ **Open Source** - Transparent and auditable

### ⚙️ Customization

- Adjustable confidence threshold (sensitive ↔ precise)
- Enable/disable detection types
- Configurable desktop app connection
- Custom presets

## Installation

### Prerequisites

- Chrome/Chromium browser v90+
- PII Detector desktop application running
- Python 3.8+ with Flask

### Steps

1. **Prepare Desktop App**

   ```bash
   pip install flask flask-cors
   # Add api_server.py to your desktop app
   ```

2. **Create Extension**

   - Copy all files from provided artifacts
   - Ensure folder structure matches

3. **Load in Chrome**

   - Open `chrome://extensions/`
   - Enable "Developer mode"
   - Click "Load unpacked"
   - Select extension folder

4. **Configure**
   - Click extension icon → ⚙️ Settings
   - Set Host: `localhost`, Port: `5000`
   - Test connection

## Usage

### Analyze Text

1. Click extension icon
2. Paste text to analyze
3. Select detection type
4. Click "🔍 Detect PII"

### Scan Web Pages

1. Click "Page Scan" tab
2. Click "📄 Scan Current Page"
3. View results

### Anonymize

1. Enter text with sensitive info
2. Click "🔒 Anonymize"
3. View replaced text with placeholders

## Architecture

```
Chrome Extension → Flask API (localhost:5000) → Desktop App → GLiNER Model
```

## Settings

- **Desktop Connection**: Host and port configuration
- **Detection**: Preset selection and threshold
- **Highlighting**: Visual feedback on pages
- **Privacy**: History and data management

## Privacy & Security

✅ All processing is local to your machine
✅ No data leaves your network
✅ No tracking or telemetry
✅ Full source code transparency

## License

See main project for licensing details.




