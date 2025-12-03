// ============================================================
// KRISHI SAHAYA - VOICE ASSISTANT (TRUE VOICE INTERACTION)
// Speech-to-Speech using Web Speech API
// ============================================================

let isVoiceModalOpen = false;
let conversationHistory = [];
let recognition = null;
let synthesis = window.speechSynthesis;
let isListening = false;
let currentLanguage = 'en';

// ============================================================
// Initialize Voice Assistant
// ============================================================

function initVoiceAssistant() {
    const voiceBtn = document.getElementById('voice-assistant-btn');
    const sendBtn = document.getElementById('voice-send-btn');
    const textInput = document.getElementById('voice-text-input');
    const micBtn = document.getElementById('voice-mic-btn');

    // Initialize Speech Recognition
    if ("webkitSpeechRecognition" in window) {
        recognition = new webkitSpeechRecognition();
        recognition.continuous = false;
        recognition.interimResults = false;

        currentLanguage = getCurrentLanguage() || "en";
        recognition.lang = currentLanguage === "kn" ? "kn-IN" : "en-IN";

        recognition.onstart = () => {
            isListening = true;
            micBtn.style.background = "#e74c3c";
            micBtn.style.animation = "pulse 1s infinite";
        };

        recognition.onend = () => {
            isListening = false;
            micBtn.style.background = "";
            micBtn.style.animation = "";
        };

        recognition.onerror = event => {
            isListening = false;
            micBtn.style.background = "";
            micBtn.style.animation = "";
            showToast("Voice error: " + event.error, "error");
        };

        recognition.onresult = event => {
            const text = event.results[0][0].transcript;
            textInput.value = text;
            sendVoiceMessage();
        };

    } else {
        if (micBtn) micBtn.style.display = "none";
    }

    if (voiceBtn) voiceBtn.addEventListener("click", openVoiceModal);
    if (sendBtn) sendBtn.addEventListener("click", sendVoiceMessage);

    if (textInput) {
        textInput.addEventListener("keypress", e => {
            if (e.key === "Enter") sendVoiceMessage();
        });
    }

    if (micBtn && recognition) {
        micBtn.addEventListener("click", toggleVoiceRecording);
    }
}

// ============================================================
// Modal Controls
// ============================================================

function openVoiceModal() {
    const modal = document.getElementById("voice-modal");
    if (!modal) return;

    modal.classList.remove("hidden");
    isVoiceModalOpen = true;

    currentLanguage = getCurrentLanguage() || "en";
    if (recognition)
        recognition.lang = currentLanguage === "kn" ? "kn-IN" : "en-IN";

    loadVoiceHistory();
}

function closeVoiceModal() {
    const modal = document.getElementById("voice-modal");
    if (!modal) return;

    modal.classList.add("hidden");
    isVoiceModalOpen = false;

    if (isListening && recognition) recognition.stop();
}

// ============================================================
// Start / Stop Voice Recording
// ============================================================

function toggleVoiceRecording() {
    if (!recognition) {
        showToast("Speech recognition unsupported.", "error");
        return;
    }

    if (!isLoggedIn()) {
        showToast("Please login first", "error");
        return;
    }

    if (isListening) {
        recognition.stop();
    } else {
        try {
            recognition.start();
            showToast("Listening...", "info");
        } catch (err) {
            console.error(err);
            showToast("Could not start voice recognition", "error");
        }
    }
}

// ============================================================
// Send Voice Query to Backend
// ============================================================

async function sendVoiceMessage() {
    const input = document.getElementById("voice-text-input");
    const query = input.value.trim();
    if (!query) return;

    if (!isLoggedIn()) {
        showToast("Please login first", "error");
        return;
    }

    input.value = "";

    addMessageToUI(query, "user");
    const typingId = addTypingIndicator();

    try {
        if (!API || !API.sendVoiceQuery) {
            console.error("API.sendVoiceQuery missing");
            removeTypingIndicator(typingId);
            addMessageToUI("Internal error (API missing).", "assistant");
            return;
        }

        const res = await API.sendVoiceQuery(query, currentLanguage);

        removeTypingIndicator(typingId);

        if (res.response) {
            addMessageToUI(res.response, "assistant");
            speakResponse(res.response, res.language);

            if (res.action) handleVoiceAction(res.action);
        } else {
            addMessageToUI("Sorry, something went wrong.", "assistant");
        }

    } catch (err) {
        console.error(err);
        removeTypingIndicator(typingId);
        addMessageToUI("Failed to process your request.", "assistant");
    }
}

// ============================================================
// Text-To-Speech
// ============================================================

function speakResponse(text, lang) {
    if (!synthesis) return;

    synthesis.cancel();

    const u = new SpeechSynthesisUtterance(text);
    u.lang = lang === "kn" ? "kn-IN" : "en-IN";
    u.pitch = 1.0;
    u.rate = 0.95;

    const voices = synthesis.getVoices();
    const match = voices.find(v => v.lang.startsWith(u.lang));
    if (match) u.voice = match;

    synthesis.speak(u);
}

// ============================================================
// Conversation UI
// ============================================================

function addMessageToUI(text, sender) {
    const convo = document.getElementById("voice-conversation");
    if (!convo) return;

    const div = document.createElement("div");
    div.className = `voice-message ${sender}`;

    const avatar = document.createElement("div");
    avatar.className = "message-avatar";
    avatar.textContent = sender === "user" ? "You" : "🌾";

    const bubble = document.createElement("div");
    bubble.className = "message-bubble";
    bubble.textContent = text;

    div.appendChild(avatar);
    div.appendChild(bubble);
    convo.appendChild(div);

    convo.scrollTop = convo.scrollHeight;
}

function addTypingIndicator() {
    const convo = document.getElementById("voice-conversation");
    if (!convo) return;

    const id = "typing-" + Date.now();
    const div = document.createElement("div");
    div.className = "voice-message assistant";
    div.id = id;

    const avatar = document.createElement("div");
    avatar.className = "message-avatar";
    avatar.textContent = "🌾";

    const bubble = document.createElement("div");
    bubble.className = "message-bubble";
    bubble.innerHTML = "<em>Typing...</em>";

    div.appendChild(avatar);
    div.appendChild(bubble);
    convo.appendChild(div);

    return id;
}

function removeTypingIndicator(id) {
    const el = document.getElementById(id);
    if (el) el.remove();
}

// ============================================================
// Load Last 5 Messages
// ============================================================

async function loadVoiceHistory() {
    if (!API || !API.getVoiceHistory) return;

    try {
        const res = await API.getVoiceHistory(5);

        if (!res.history) return;

        const convo = document.getElementById("voice-conversation");
        if (!convo) return;

        convo.innerHTML = "";

        res.history.forEach(item => {
            addMessageToUI(item.query, "user");
            addMessageToUI(item.response, "assistant");
        });
    } catch (err) {
        console.error("History error:", err);
    }
}

// ============================================================
// Navigation Handler
// ============================================================

function handleVoiceAction(action) {
    showToast("Navigating: " + action, "info");

    setTimeout(() => {
        closeVoiceModal();
        switch (action) {
            case "crop_recommendation": loadCropRecommendationPage(); break;
            case "disease_detection": loadDiseaseDetectionPage(); break;
            case "market_prices": loadMarketPricesPage(); break;
            case "schemes": loadSchemesPage(); break;
            case "encyclopedia": loadEncyclopediaPage(); break;
            case "dashboard": loadDashboard(); break;
        }
    }, 600);
}

// ============================================================
// Mic Pulse Animation
// ============================================================

const style = document.createElement("style");
style.textContent = `
    @keyframes pulse {
        0%,100% { transform: scale(1); }
        50% { transform: scale(1.12); }
    }
`;
document.head.appendChild(style);

// ============================================================
// Ready Event
// ============================================================

document.addEventListener("DOMContentLoaded", () => {
    initVoiceAssistant();
    if (speechSynthesis) speechSynthesis.getVoices();
});

console.log("✅ voice.js loaded");
