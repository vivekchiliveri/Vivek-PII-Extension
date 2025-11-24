# Code Review: PII Shield Project

Hey! I've gone through the `PII Shield` and `pii-shield-chrome-extension` repositories. Overall, you've built a solid foundation here—the separation between the Flask backend and the Chrome extension frontend is clean, and the use of GLiNER for PII detection is a great choice.

However, there are a few critical bugs and some architectural improvements we need to address before this is production-ready. I've broken this down by component so you can tackle them one by one.

## 🚨 Critical Fixes Required

### 1. The "Restore" Feature is Broken
**Location:** `pii-shield-chrome-extension/side-panel/side-panel.js` vs `PII SHEILD/api_server.py`

You're calling a non-existent endpoint in the extension.
-   **Your Code (`side-panel.js`):** Calls `POST /api/restore-llm`
-   **The Backend (`api_server.py`):** Exposes `POST /api/restore`

**Fix:** You have two options:
1.  **Frontend Fix:** Update `side-panel.js` to use `/api/restore`. Note that `/api/restore` currently uses `restore_from_session` (basic restore).
2.  **Backend Fix (Recommended):** The logic for `restore_llm` actually exists in `model_handler.py` (`restore_llm_output_from_session`), but you forgot to expose it in `api_server.py`. I recommend adding the `/api/restore-llm` route to `api_server.py` to leverage the smarter restoration logic you wrote.

### 2. Security: XSS Vulnerability in Side Panel
**Location:** `pii-shield-chrome-extension/side-panel/side-panel.js`

In `updateInfo` (line 473), you're using `innerHTML`:
```javascript
infoBox.innerHTML = message;
```
If the backend returns an error message containing malicious script tags (e.g., if a user tries to anonymize `<img src=x onerror=alert(1)>` and the server echoes it back in an error), this will execute in the extension context.

**Fix:** Always use `textContent` unless you absolutely need HTML. If you need bold text, create child elements or use a sanitizer.
```javascript
infoBox.textContent = message; // Safer
```

### 3. Network Security: API Exposed to Public
**Location:** `PII SHEILD/api_server.py`

You're running the Flask app with `host='0.0.0.0'`.
```python
app.run(host=host, port=port, debug=debug, use_reloader=False)
```
This opens the port to your entire local network. Anyone on the same WiFi could send requests to your local PII detector.

**Fix:** Change the default host to `127.0.0.1` (localhost) so it only accepts connections from your own machine.

---

## 🔍 Deep Dive: Component Analysis

### Backend (`PII SHEILD`)

#### `model_handler.py`
-   **Smart Restoration Logic:** Your `_smart_restore` (line 470) is clever, but be careful with `re.sub`. If one placeholder is a substring of another (unlikely with your naming convention, but possible if logic changes), you might get partial replacements. You're sorting by length (line 485), which is the correct approach—good job there.
-   **Session Management:** You're storing sessions in memory (`self.sessions`). If the server restarts, all session data is lost, and users can't restore their text.
    -   *Improvement:* Consider using a lightweight database like SQLite or even dumping sessions to a JSON file on disk so they persist across restarts.

#### `api_server.py`
-   **Input Validation:** You have a 50k character limit (line 93). This is good practice to prevent DoS attacks.
-   **Error Handling:** You're printing stack traces to stdout. In a production environment, use the `logging` module instead of `print`, so we can route logs properly.

### Frontend (`pii-shield-chrome-extension`)

#### `manifest.json` & Permissions
-   **Permissions:** You've requested `activeTab`, `scripting`, `contextMenus`, `storage`, `sidePanel`. This looks appropriate.
-   **Host Permissions:** `<all_urls>` is very broad. If we only need to inject scripts when the user explicitly clicks "Analyze Page", we might be able to reduce this scope, but for a general-purpose tool, it's often unavoidable. Just be aware this triggers a scary warning during installation.

#### `content/content.js`
-   **Highlighting Logic:** Your `highlightEntities` function replaces text nodes with HTML spans.
    ```javascript
    node.parentNode.replaceChild(span.firstChild, node);
    ```
    **Warning:** This is "destructive" to the DOM. If the web page has event listeners attached to that specific text node or relies on exact DOM structure (like React/Vue apps), this might break the page's functionality.
    -   *Improvement:* For a v2, consider using the [CSS Custom Highlight API](https://developer.mozilla.org/en-US/docs/Web/API/CSS_Custom_Highlight_API) which paints over text without modifying the DOM structure. It's much safer for modern web apps.

#### `side-panel.html`
-   **CSP:** You're missing a Content Security Policy (CSP) meta tag. Even though Manifest V3 enforces a strict CSP, it's good practice to declare one to prevent accidental loading of external resources.
-   **Styles:** You have a lot of CSS in the `<style>` block. Move this to a separate `side-panel.css` file. It makes the HTML easier to read and allows the browser to cache the CSS.

## 🛠️ Robustness & Best Practices

### Input Robustness
-   **Unicode/Emoji:** Have you tested with text containing emojis or non-Latin characters? GLiNER usually handles this well, but regex patterns (like `[A-Z]`) might fail on accented characters (e.g., "Müller").
    -   *Action:* Add a test case in `test_pii.py` with international characters.

### Device Compatibility
-   **Screen Sizes:** The side panel width is user-adjustable in Chrome. Ensure your CSS uses flexbox/grid (which you are doing) to handle narrow widths gracefully.
-   **OS Differences:** The file paths in Python are handled well (`os.path.join` is implied or relative imports used), so this should work on Windows/Mac/Linux.

## 🚀 Next Steps for You
1.  **Fix the API mismatch** immediately. The extension is currently unusable for restoration.
2.  **Patch the XSS** in `side-panel.js`.
3.  **Refactor CSS** in `side-panel.html` to a separate file.
4.  **Test** the "Restore" flow with a real LLM output to see if the fuzzy matching holds up.

Let me know once you've pushed these fixes!
