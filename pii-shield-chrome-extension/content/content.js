// Listen for messages from popup or background script
chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
    if (request.action === 'extractPageText') {
        const text = extractPageText();
        sendResponse({ text: text });
    }

    if (request.action === 'highlightDetected') {
        highlightEntities(request.entities);
        sendResponse({ status: 'highlighted' });
    }

    if (request.action === 'clearHighlight') {
        clearHighlights();
        sendResponse({ status: 'cleared' });
    }
});

// Extract all visible text from the current page
function extractPageText() {
    // Create a tree walker to traverse all text nodes
    const walker = document.createTreeWalker(
        document.body,
        NodeFilter.SHOW_TEXT,
        null,
        false
    );

    let text = '';
    let node;

    while (node = walker.nextNode()) {
        const parent = node.parentElement;

        // Skip hidden elements and script/style tags
        if (parent.tagName === 'SCRIPT' ||
            parent.tagName === 'STYLE' ||
            parent.tagName === 'META' ||
            parent.tagName === 'NOSCRIPT' ||
            getComputedStyle(parent).display === 'none') {
            continue;
        }

        // Get text content and trim
        const nodeText = node.textContent.trim();
        if (nodeText) {
            text += nodeText + ' ';
        }
    }

    // Limit to first 10,000 characters for performance
    return text.substring(0, 10000);
}

// Highlight detected PII entities on the page using CSS Custom Highlight API
function highlightEntities(entities) {
    clearHighlights();

    if (!entities || entities.length === 0) return;

    if (!CSS.highlights) {
        console.warn('CSS Custom Highlight API not supported');
        return;
    }

    const ranges = [];
    const walker = document.createTreeWalker(
        document.body,
        NodeFilter.SHOW_TEXT,
        null,
        false
    );

    let currentPos = 0;
    let node;

    // Map text nodes to ranges
    while (node = walker.nextNode()) {
        const nodeText = node.textContent;
        const nodeEnd = currentPos + nodeText.length;

        for (const entity of entities) {
            // Check intersection
            const start = Math.max(currentPos, entity.start);
            const end = Math.min(nodeEnd, entity.end);

            if (start < end) {
                const range = new Range();
                range.setStart(node, start - currentPos);
                range.setEnd(node, end - currentPos);
                ranges.push(range);
            }
        }

        currentPos = nodeEnd;
    }

    // Register the highlight
    const highlight = new Highlight(...ranges);
    CSS.highlights.set('pii-found', highlight);

    // Add styles
    if (!document.getElementById('pii-highlight-styles')) {
        const style = document.createElement('style');
        style.id = 'pii-highlight-styles';
        style.textContent = `
            ::highlight(pii-found) {
                background-color: #f0883e;
                color: white;
                border-radius: 3px;
            }
        `;
        document.head.appendChild(style);
    }
}

// Clear all highlights
function clearHighlights() {
    if (CSS.highlights) {
        CSS.highlights.delete('pii-found');
    }
}

// Log that content script has loaded
console.log('✓ PII Shield content script loaded successfully');