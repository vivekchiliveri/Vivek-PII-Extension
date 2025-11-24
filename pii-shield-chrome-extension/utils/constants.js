const CONSTANTS = {
    DEFAULT_HOST: 'localhost',
    DEFAULT_PORT: 5000,
    DEFAULT_THRESHOLD: 0.3,
    DEFAULT_PRESET: 'all',

    API_BASE: '/api',
    ENDPOINTS: {
        HEALTH: '/health',
        DETECT_PII: '/detect-pii',
        ANONYMIZE: '/anonymize'
    },

    PRESETS: {
        all: {
            name: '🌐 All PII Types',
            labels: ['person', 'email', 'phone', 'address', 'ssn', 'credit card', 'passport', 'location']
        },
        personal: {
            name: '👤 Personal Info',
            labels: ['person', 'name', 'email', 'phone', 'address', 'date of birth']
        },
        financial: {
            name: '💰 Financial Data',
            labels: ['credit card', 'bank account', 'ssn', 'tax id', 'routing number']
        },
        medical: {
            name: '🏥 Medical Records',
            labels: ['medical record number', 'patient id', 'diagnosis', 'medication']
        },
        ids: {
            name: '🆔 Government IDs',
            labels: ['passport', 'driver license', 'national id', 'ssn', 'tax id']
        },
        contact: {
            name: '🌍 Contact & Location',
            labels: ['email', 'phone', 'address', 'city', 'state', 'country']
        },
        digital: {
            name: '🔐 Digital Identifiers',
            labels: ['username', 'user id', 'ip address', 'device id', 'mac address']
        }
    },

    STORAGE: {
        SETTINGS: 'pii_shield_settings',
        HISTORY: 'pii_detection_history',
        CACHE: 'pii_detection_cache'
    }
};

