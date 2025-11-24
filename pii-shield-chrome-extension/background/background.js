// ============================================
// FILE: background/background.js - SIDE PANEL OPTIMIZED
// ============================================

// Initialize extension with error handling
chrome.runtime.onInstalled.addListener(() => {
    console.log('✓ PII Shield v2.0 installed');

    // Enable side panel to open on action click with wider default width
    chrome.sidePanel.setPanelBehavior({ 
        openPanelOnActionClick: true 
    }).catch(err => 
        console.warn('Side panel behavior error:', err)
    );

    // Set side panel width to maximum reasonable size
    try {
        chrome.sidePanel.setOptions({
            tabId: chrome.tabs.TAB_ID_NONE,
            path: "side-panel/side-panel.html",
            enabled: true
        });
    } catch (e) {
        console.log('Side panel options not available in this Chrome version');
    }

    // ✅ FIX: Add error handling for storage read
    chrome.storage.sync.get('settings', (result) => {
        if (chrome.runtime.lastError) {
            console.error('Storage read error:', chrome.runtime.lastError);
            return;
        }

        if (!result.settings) {
            const defaultSettings = {
                desktopHost: 'localhost',
                desktopPort: 5000,
                enableHighlight: true,
                defaultPreset: 'all',
                defaultThreshold: 30,
                autoDetect: false,
                semanticAnalysis: true,
                contextAware: true,
                saveHistory: true
            };
            
            chrome.storage.sync.set({ settings: defaultSettings }, () => {
                if (chrome.runtime.lastError) {
                    console.error('Settings init failed:', chrome.runtime.lastError);
                } else {
                    console.log('✓ Default settings initialized');
                }
            });
        }
    });

    // ✅ FIX: Clear existing context menus before creating new ones
    chrome.contextMenus.removeAll(() => {
        createContextMenus();
    });
});

// ✅ Create context menus safely
function createContextMenus() {
    chrome.contextMenus.create({
        id: 'analyze-selection',
        title: '🔍 Analyze Selection with PII Shield',
        contexts: ['selection']
    }, () => {
        if (chrome.runtime.lastError) {
            console.warn('Context menu creation error:', chrome.runtime.lastError);
        }
    });

    chrome.contextMenus.create({
        id: 'analyze-page',
        title: '📄 Scan Entire Page',
        contexts: ['page']
    }, () => {
        if (chrome.runtime.lastError) {
            console.warn('Context menu creation error:', chrome.runtime.lastError);
        }
    });

    chrome.contextMenus.create({
        id: 'highlight-toggle',
        title: '✨ Toggle Highlights',
        contexts: ['page']
    }, () => {
        if (chrome.runtime.lastError) {
            console.warn('Context menu creation error:', chrome.runtime.lastError);
        }
    });
}

// ✅ Handle context menu clicks with proper tab validation
chrome.contextMenus.onClicked.addListener((info, tab) => {
    if (!tab || !tab.id) {
        console.error('Invalid tab context');
        return;
    }

    if (info.menuItemId === 'analyze-selection') {
        // Open side panel and send selected text
        chrome.sidePanel.open({ tabId: tab.id }, () => {
            if (chrome.runtime.lastError) {
                console.error('Side panel error:', chrome.runtime.lastError);
                return;
            }
            
            // Send text to side panel
            chrome.tabs.sendMessage(tab.id, {
                action: 'sendToSidePanel',
                text: info.selectionText
            }).catch(err => console.log('Message send error:', err));
        });
    } 
    else if (info.menuItemId === 'analyze-page') {
        chrome.sidePanel.open({ tabId: tab.id });
    }
    else if (info.menuItemId === 'highlight-toggle') {
        chrome.tabs.sendMessage(tab.id, {
            action: 'toggleHighlights'
        }).catch(err => console.warn('Content script not available:', err));
    }
});

// Open side panel on action click (already handled by setPanelBehavior)
chrome.action.onClicked.addListener((tab) => {
    chrome.sidePanel.open({ tabId: tab.id }).catch(err => 
        console.error('Side panel error:', err)
    );
});

// ✅ Improved message handling with proper validation and error handling
chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
    
    if (request.action === 'getSettings') {
        chrome.storage.sync.get('settings', (result) => {
            if (chrome.runtime.lastError) {
                sendResponse({ error: chrome.runtime.lastError.message });
            } else {
                sendResponse(result.settings || {});
            }
        });
        return true;
    }

    if (request.action === 'saveSettings') {
        chrome.storage.sync.set({ settings: request.settings }, () => {
            if (chrome.runtime.lastError) {
                sendResponse({ success: false, error: chrome.runtime.lastError.message });
            } else {
                sendResponse({ success: true });
            }
        });
        return true;
    }

    if (request.action === 'highlightEntities') {
        if (!sender.tab || !sender.tab.id) {
            sendResponse({ status: 'error', message: 'Invalid tab context' });
            return;
        }

        chrome.tabs.sendMessage(sender.tab.id, {
            action: 'highlightDetected',
            entities: request.entities,
            preset: request.preset
        }).catch(err => console.log('Highlight error:', err));
        
        sendResponse({ status: 'sent' });
    }

    if (request.action === 'clearHighlights') {
        if (!sender.tab || !sender.tab.id) {
            sendResponse({ status: 'error', message: 'Invalid tab context' });
            return;
        }

        chrome.tabs.sendMessage(sender.tab.id, {
            action: 'clearHighlight'
        }).catch(err => console.log('Clear highlight error:', err));
        
        sendResponse({ status: 'cleared' });
    }

    if (request.action === 'extractPageText') {
        if (!sender.tab || !sender.tab.id) {
            sendResponse({ error: 'Invalid tab context' });
            return true;
        }

        chrome.tabs.sendMessage(sender.tab.id, {
            action: 'extractPageText'
        }, (response) => {
            if (chrome.runtime.lastError) {
                sendResponse({ error: chrome.runtime.lastError.message });
            } else {
                sendResponse(response);
            }
        });
        return true;
    }

    if (request.action === 'saveToHistory') {
        chrome.storage.local.get('detectionHistory', (result) => {
            if (chrome.runtime.lastError) {
                console.error('History read error:', chrome.runtime.lastError);
                sendResponse({ success: false });
                return;
            }

            const history = result.detectionHistory || [];
            
            const newEntry = {
                text: request.text,
                entitiesCount: request.entitiesCount,
                timestamp: new Date().toISOString(),
                preset: request.preset
            };
            
            const updatedHistory = [newEntry, ...history].slice(0, 50);
            
            chrome.storage.local.set({ detectionHistory: updatedHistory }, () => {
                if (chrome.runtime.lastError) {
                    console.error('History save failed:', chrome.runtime.lastError);
                    sendResponse({ success: false });
                } else {
                    console.log('✓ Detection saved to history');
                    sendResponse({ success: true });
                }
            });
        });
        return true;
    }

    if (request.action === 'getHistory') {
        chrome.storage.local.get('detectionHistory', (result) => {
            if (chrome.runtime.lastError) {
                console.error('History read error:', chrome.runtime.lastError);
                sendResponse([]);
            } else {
                sendResponse(result.detectionHistory || []);
            }
        });
        return true;
    }

    if (request.action === 'clearHistory') {
        chrome.storage.local.set({ detectionHistory: [] }, () => {
            if (chrome.runtime.lastError) {
                console.error('History clear failed:', chrome.runtime.lastError);
                sendResponse({ success: false });
            } else {
                console.log('✓ Detection history cleared');
                sendResponse({ success: true });
            }
        });
        return true;
    }

    // ✅ NEW: Forward messages between side panel and content script
    if (request.action === 'setAnalysisText') {
        if (sender.tab && sender.tab.id) {
            chrome.tabs.sendMessage(sender.tab.id, {
                action: 'setAnalysisText',
                text: request.text
            }).catch(err => console.log('Forward error:', err));
        }
        sendResponse({ status: 'forwarded' });
    }
});

// Listen for tab updates
chrome.tabs.onActivated.addListener((activeInfo) => {
    console.log('✓ Tab activated:', activeInfo.tabId);
});

// Log startup
chrome.runtime.onStartup.addListener(() => {
    console.log('✓ PII Shield started');
});

console.log('✓ background.js loaded and ready');