class APIClient {
    constructor() {
        this.baseURL = this.getBaseURL();
    }

    getBaseURL() {
        return new Promise((resolve) => {
            chrome.storage.sync.get('settings', (result) => {
                const settings = result.settings || {};
                const host = settings.desktopHost || CONSTANTS.DEFAULT_HOST;
                const port = settings.desktopPort || CONSTANTS.DEFAULT_PORT;
                resolve(`http://${host}:${port}`);
            });
        });
    }

    async request(endpoint, method = 'GET', body = null) {
        try {
            const url = await this.baseURL;
            const options = {
                method: method,
                headers: {
                    'Content-Type': 'application/json'
                }
            };

            if (body) {
                options.body = JSON.stringify(body);
            }

            const response = await fetch(`${url}${endpoint}`, options);

            if (!response.ok) {
                throw new Error(`HTTP ${response.status}: ${response.statusText}`);
            }

            return await response.json();
        } catch (error) {
            console.error('API request failed:', error);
            throw error;
        }
    }

    async detectPII(text, labels, threshold = 0.3) {
        return this.request(CONSTANTS.ENDPOINTS.DETECT_PII, 'POST', {
            text: text,
            labels: labels,
            threshold: threshold,
            action: 'detect'
        });
    }

    async anonymizeText(text, labels, threshold = 0.3) {
        return this.request(CONSTANTS.ENDPOINTS.DETECT_PII, 'POST', {
            text: text,
            labels: labels,
            threshold: threshold,
            action: 'anonymize'
        });
    }

    async checkHealth() {
        return this.request(CONSTANTS.ENDPOINTS.HEALTH, 'GET');
    }
}

