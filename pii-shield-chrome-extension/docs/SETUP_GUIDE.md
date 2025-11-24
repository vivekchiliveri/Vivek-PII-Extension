# Setup Guide

## Complete Setup Instructions

### 1. Create Folder Structure

```bash
mkdir -p pii-shield-chrome-extension/{popup,content,background,options,utils,icons,docs}
```

### 2. Copy All Files

Copy all code from artifacts into corresponding files

### 3. Load in Chrome

- Go to chrome://extensions/
- Enable Developer mode
- Click Load unpacked
- Select pii-shield-chrome-extension folder

### 4. Configure Settings

- Click extension icon
- Click ⚙️ Settings
- Set host and port
- Test connection

### 5. Test Detection

- Paste sample text with PII
- Click "Detect PII"
- View results
