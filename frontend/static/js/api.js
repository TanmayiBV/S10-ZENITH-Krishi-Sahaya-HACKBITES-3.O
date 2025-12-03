// ============================================================
// KRISHI SAHAYA - API INTEGRATION
// All backend API calls
// ============================================================

const API = {
    // ============================================================
    // AUTHENTICATION
    // ============================================================

    async register(userData) {
        try {
            const response = await fetch(`${API_BASE_URL}/api/auth/register`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(userData)
            });

            const data = await response.json();

            if (response.ok) {
                saveUserId(data.user_id);
                if (data.context) saveUserContext(data.context);
                return { success: true, data };
            } else {
                throw new Error(data.error || 'Registration failed');
            }
        } catch (error) {
            console.error('Register error:', error);
            return { success: false, error: error.message };
        }
    },

    async login(phone) {
        try {
            const response = await fetch(`${API_BASE_URL}/api/auth/login`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ phone })
            });

            const data = await response.json();

            if (response.ok) {
                saveUserId(data.user_id);
                saveUserContext(data.context);
                return { success: true, data };
            } else {
                throw new Error(data.error || 'Login failed');
            }
        } catch (error) {
            console.error('Login error:', error);
            return { success: false, error: error.message };
        }
    },

    // ============================================================
    // CROP MANAGEMENT
    // ============================================================

    async getCropRecommendations(customNPK = null) {
        const userId = getCurrentUserId();
        if (!userId) throw new Error('User not logged in');

        try {
            const response = await fetch(`${API_BASE_URL}/api/crop/recommend`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-User-ID': userId
                },
                body: JSON.stringify({ custom_npk: customNPK })
            });

            return await response.json();
        } catch (error) {
            console.error('Crop recommendation error:', error);
            throw error;
        }
    },

    async selectCrop(cropName) {
        const userId = getCurrentUserId();
        if (!userId) throw new Error('User not logged in');

        try {
            const response = await fetch(`${API_BASE_URL}/api/crop/select`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-User-ID': userId
                },
                body: JSON.stringify({ crop_name: cropName })
            });

            return await response.json();
        } catch (error) {
            console.error('Crop selection error:', error);
            throw error;
        }
    },

    async getCropEncyclopedia(cropName, language = 'en') {
        try {
            const response = await fetch(
                `${API_BASE_URL}/api/crop/encyclopedia/${cropName}?language=${language}`
            );

            return await response.json();
        } catch (error) {
            console.error('Encyclopedia error:', error);
            throw error;
        }
    },

    async getCropProgress() {
        const userId = getCurrentUserId();
        if (!userId) throw new Error('User not logged in');

        try {
            const response = await fetch(
                `${API_BASE_URL}/api/crop/progress?user_id=${userId}`
            );

            return await response.json();
        } catch (error) {
            console.error('Crop progress error:', error);
            throw error;
        }
    },

    // ============================================================
    // DISEASE DETECTION
    // ============================================================

    async detectDisease(imageFile) {
        const userId = getCurrentUserId();
        if (!userId) throw new Error('User not logged in');

        try {
            const formData = new FormData();
            formData.append('image', imageFile);
            formData.append('user_id', userId);

            const response = await fetch(`${API_BASE_URL}/api/disease/detect`, {
                method: 'POST',
                headers: { 'X-User-ID': userId },
                body: formData
            });

            return await response.json();
        } catch (error) {
            console.error('Disease detection error:', error);
            throw error;
        }
    },

    async getDiseaseHistory(limit = 10) {
        const userId = getCurrentUserId();
        if (!userId) throw new Error('User not logged in');

        try {
            const response = await fetch(
                `${API_BASE_URL}/api/disease/history?user_id=${userId}&limit=${limit}`
            );

            return await response.json();
        } catch (error) {
            console.error('Disease history error:', error);
            throw error;
        }
    },

    // ============================================================
    // GOVERNMENT SCHEMES
    // ============================================================

    async getEligibleSchemes() {
        const userId = getCurrentUserId();
        if (!userId) throw new Error('User not logged in');

        try {
            const language = getCurrentLanguage();
            const response = await fetch(
                `${API_BASE_URL}/api/schemes/eligible?user_id=${userId}&language=${language}`
            );

            return await response.json();
        } catch (error) {
            console.error('Schemes error:', error);
            throw error;
        }
    },

    async claimScheme(schemeId, schemeName) {
        const userId = getCurrentUserId();
        if (!userId) throw new Error('User not logged in');

        try {
            const response = await fetch(`${API_BASE_URL}/api/schemes/claim`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-User-ID': userId
                },
                body: JSON.stringify({ scheme_id: schemeId, scheme_name: schemeName })
            });

            return await response.json();
        } catch (error) {
            console.error('Claim scheme error:', error);
            throw error;
        }
    },

    // ============================================================
    // MARKET PRICES
    // ============================================================

    async getMarketPrices(cropName, district = null) {
        const userId = getCurrentUserId();

        try {
            let url = `${API_BASE_URL}/api/market/prices?crop=${cropName}`;
            if (district) url += `&district=${district}`;
            if (userId) url += `&user_id=${userId}`;

            const response = await fetch(url);
            return await response.json();
        } catch (error) {
            console.error('Market prices error:', error);
            throw error;
        }
    },

    async getMarketTrends(cropName) {
        try {
            const response = await fetch(
                `${API_BASE_URL}/api/market/trends?crop=${cropName}`
            );

            return await response.json();
        } catch (error) {
            console.error('Market trends error:', error);
            throw error;
        }
    },

    // ============================================================
    // DASHBOARD
    // ============================================================

    async getDashboard() {
        const userId = getCurrentUserId();
        if (!userId) throw new Error('User not logged in');

        try {
            const response = await fetch(
                `${API_BASE_URL}/api/dashboard?user_id=${userId}`
            );

            return await response.json();
        } catch (error) {
            console.error('Dashboard error:', error);
            throw error;
        }
    },

    // ============================================================
    // CONTEXT (RENAMED TO AVOID COLLISION)
    // ============================================================

    async fetchUserContext() {
        const userId = getCurrentUserId();
        if (!userId) throw new Error('User not logged in');

        try {
            const response = await fetch(
                `${API_BASE_URL}/api/context?user_id=${userId}`
            );

            const data = await response.json();
            if (data.context) saveUserContext(data.context);

            return data;
        } catch (error) {
            console.error('Context error:', error);
            throw error;
        }
    },

    // ============================================================
    // WEATHER
    // ============================================================

    async refreshWeather() {
        const userId = getCurrentUserId();
        if (!userId) throw new Error('User not logged in');

        try {
            const response = await fetch(`${API_BASE_URL}/api/weather/refresh`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-User-ID': userId
                }
            });

            return await response.json();
        } catch (error) {
            console.error('Weather refresh error:', error);
            throw error;
        }
    },

    // ============================================================
    // VOICE ASSISTANT
    // ============================================================

    async sendVoiceQuery(query, language = 'en') {
        const userId = getCurrentUserId();
        if (!userId) throw new Error('User not logged in');

        try {
            const response = await fetch(`${API_BASE_URL}/api/voice/query`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-User-ID': userId
                },
                body: JSON.stringify({ query, language })
            });

            return await response.json();
        } catch (error) {
            console.error('Voice query error:', error);
            throw error;
        }
    },

    async getVoiceHistory(limit = 10) {
        const userId = getCurrentUserId();
        if (!userId) throw new Error('User not logged in');

        try {
            const response = await fetch(
                `${API_BASE_URL}/api/voice/history?user_id=${userId}&limit=${limit}`
            );

            return await response.json();
        } catch (error) {
            console.error('Voice history error:', error);
            throw error;
        }
    },

    // ============================================================
    // HEALTH
    // ============================================================

    async healthCheck() {
        try {
            const response = await fetch(`${API_BASE_URL}/api/health`);
            return await response.json();
        } catch (error) {
            console.error('Health check error:', error);
            throw error;
        }
    }
};

console.log('✅ API.js loaded');
