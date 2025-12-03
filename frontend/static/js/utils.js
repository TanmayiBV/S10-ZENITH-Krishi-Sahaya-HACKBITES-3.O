// ============================================================
// KRISHI SAHAYA - UTILITY FUNCTIONS
// Common utilities used across the app
// ============================================================
'use strict';

// API Base URL
const API_BASE_URL = window.location.origin;

// Local Storage Keys
const STORAGE_KEYS = {
    USER_ID: 'krishi_user_id',
    USER_CONTEXT: 'krishi_user_context',
    LANGUAGE: 'krishi_language'
};

// ============================================================
// Local Storage Helpers
// ============================================================

function saveToStorage(key, value) {
    try {
        localStorage.setItem(key, JSON.stringify(value));
        return true;
    } catch (e) {
        console.error('Storage error:', e);
        return false;
    }
}

function getFromStorage(key) {
    try {
        const item = localStorage.getItem(key);
        return item ? JSON.parse(item) : null;
    } catch (e) {
        console.error('Storage retrieval error:', e);
        return null;
    }
}

function removeFromStorage(key) {
    try {
        localStorage.removeItem(key);
    } catch (e) {
        console.error('Storage removal error:', e);
    }
}

function clearStorage() {
    try {
        localStorage.clear();
    } catch (e) {
        console.error('Storage clear error:', e);
    }
}

// ============================================================
// User Session Management
// ============================================================

function getCurrentUserId() {
    return getFromStorage(STORAGE_KEYS.USER_ID);
}

function saveUserId(userId) {
    saveToStorage(STORAGE_KEYS.USER_ID, userId);
}

function getUserContext() {
    return getFromStorage(STORAGE_KEYS.USER_CONTEXT);
}

function saveUserContext(context) {
    saveToStorage(STORAGE_KEYS.USER_CONTEXT, context);
}

function getCurrentLanguage() {
    return getFromStorage(STORAGE_KEYS.LANGUAGE) || 'en';
}

function setLanguage(lang) {
    saveToStorage(STORAGE_KEYS.LANGUAGE, lang);
}

function isLoggedIn() {
    return getCurrentUserId() !== null && getCurrentUserId() !== undefined;
}

function logout() {
    clearStorage();
    window.location.href = '/';
}

// ============================================================
// UI Helpers
// ============================================================

function showLoading() {
    const spinner = document.getElementById('loading-spinner');
    if (spinner) spinner.classList.remove('hidden');
}

function hideLoading() {
    const spinner = document.getElementById('loading-spinner');
    if (spinner) spinner.classList.add('hidden');
}

function showToast(message, type = 'info') {
    const container = document.getElementById('toast-container');
    if (!container) return;

    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;

    const icon = type === 'success' ? '✓' : type === 'error' ? '✕' : 'ℹ';

    toast.innerHTML = `
        <span style="font-size: 1.5rem; margin-right: 0.5rem;">${icon}</span>
        <span>${message}</span>
    `;

    container.appendChild(toast);

    // keep it visible briefly then slide out and remove
    setTimeout(() => {
        // Add a class to trigger CSS slide-out if present
        toast.classList.add('toast-exit');

        // If no CSS animation, set a fallback removal after 300ms
        const removeAfter = 350;
        setTimeout(() => {
            if (toast && toast.parentNode) {
                toast.parentNode.removeChild(toast);
            }
        }, removeAfter);
    }, 3000);
}

// ============================================================
// Date & Time Helpers
// ============================================================

function formatDate(dateString) {
    if (!dateString) return 'N/A';
    const date = new Date(dateString);
    if (Number.isNaN(date.getTime())) return 'Invalid date';
    return date.toLocaleDateString('en-IN', {
        year: 'numeric',
        month: 'short',
        day: 'numeric'
    });
}

function getDaysAgo(dateString) {
    if (!dateString) return 0;
    const date = new Date(dateString);
    if (Number.isNaN(date.getTime())) return 0;
    const now = new Date();
    const diffTime = Math.abs(now - date);
    const diffDays = Math.floor(diffTime / (1000 * 60 * 60 * 24));
    return diffDays;
}

function getTimeAgo(dateString) {
    if (!dateString) return 'Unknown';

    const date = new Date(dateString);
    if (Number.isNaN(date.getTime())) return 'Unknown';
    const now = new Date();
    const seconds = Math.floor((now - date) / 1000);

    if (seconds < 60) return 'Just now';
    const minutes = Math.floor(seconds / 60);
    if (minutes < 60) return `${minutes}m ago`;
    const hours = Math.floor(minutes / 60);
    if (hours < 24) return `${hours}h ago`;
    const days = Math.floor(hours / 24);
    if (days < 30) return `${days}d ago`;
    const months = Math.floor(days / 30);
    return `${months}mo ago`;
}

// ============================================================
// Location Helpers
// ============================================================

function getCurrentLocation() {
    return new Promise((resolve, reject) => {
        if (!navigator.geolocation) {
            reject(new Error('Geolocation not supported'));
            return;
        }

        navigator.geolocation.getCurrentPosition(
            position => {
                resolve({
                    latitude: position.coords.latitude,
                    longitude: position.coords.longitude
                });
            },
            error => {
                reject(error);
            },
            {
                enableHighAccuracy: true,
                timeout: 10000,
                maximumAge: 300000
            }
        );
    });
}

// ============================================================
// Image Helpers
// ============================================================

function compressImage(file, maxWidth = 800, quality = 0.8) {
    return new Promise((resolve, reject) => {
        if (!file) {
            reject(new Error('No file provided'));
            return;
        }

        // For debugging in dev
        try {
            console.log('Compressing image:', file.name, file.size, 'bytes');
        } catch (e) {
            // ignore if file doesn't have name/size
        }

        const reader = new FileReader();

        reader.onload = (e) => {
            const img = new Image();

            img.onload = () => {
                const canvas = document.createElement('canvas');
                let width = img.width;
                let height = img.height;

                console.log('Original dimensions:', width, 'x', height);

                // Calculate new dimensions
                if (width > maxWidth) {
                    height = Math.round((height * maxWidth) / width);
                    width = maxWidth;
                }

                console.log('Compressed dimensions:', width, 'x', height);

                canvas.width = width;
                canvas.height = height;

                const ctx = canvas.getContext('2d');
                ctx.drawImage(img, 0, 0, width, height);

                // Convert canvas to blob, then to File
                canvas.toBlob(
                    blob => {
                        if (blob) {
                            console.log('✅ Compression successful:', blob.size, 'bytes');
                            try {
                                const compressedFile = new File([blob], file.name || 'image.jpg', {
                                    type: 'image/jpeg',
                                    lastModified: Date.now()
                                });
                                resolve(compressedFile);
                            } catch (e) {
                                // Some environments may not allow File constructor
                                // Return the blob as fallback with a name property
                                blob.name = file.name || 'image.jpg';
                                resolve(blob);
                            }
                        } else {
                            console.error('Canvas toBlob returned null');
                            reject(new Error('Image compression failed'));
                        }
                    },
                    'image/jpeg',
                    quality
                );
            };

            img.onerror = (error) => {
                console.error('Image load error:', error);
                reject(new Error('Failed to load image for compression'));
            };

            img.src = e.target.result;
        };

        reader.onerror = (error) => {
            console.error('FileReader error:', error);
            reject(new Error('Failed to read image file'));
        };

        reader.readAsDataURL(file);
    });
}

// ============================================================
// Number Formatting
// ============================================================

function formatCurrency(amount) {
    return new Intl.NumberFormat('en-IN', {
        style: 'currency',
        currency: 'INR',
        maximumFractionDigits: 0
    }).format(amount);
}

function formatNumber(num) {
    return new Intl.NumberFormat('en-IN').format(num);
}

// ============================================================
// Validation Helpers
// ============================================================

function isValidPhone(phone) {
    const phoneRegex = /^[6-9]\d{9}$/;
    return phoneRegex.test(String(phone));
}

function isValidEmail(email) {
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return emailRegex.test(String(email).toLowerCase());
}

// ============================================================
// Debounce Function
// ============================================================

function debounce(func, wait = 300) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

// ============================================================
// Final log
// ============================================================

console.log('✅ Utils.js loaded');
