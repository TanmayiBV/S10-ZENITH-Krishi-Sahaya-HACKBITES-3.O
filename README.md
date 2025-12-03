# 🌾 Krishi Sahaya - AI-Powered Agricultural Assistant

## 🎯 Overview
Krishi Sahaya is an all-in-one agricultural platform for farmers in Karnataka (expandable to all India), providing:
- **AI Crop Recommendations** based on soil, weather, and location
- **Disease Detection** using computer vision with financial impact analysis
- **Government Scheme Finder** with eligibility matching
- **Live Mandi Prices** from eNAM API
- **Bilingual Voice Assistant** (Kannada/English) powered by Google Gemini
- **WhatsApp Alerts** for weather, fertilizer reminders, and disease warnings

## 🏆 Hackathon Project
Built for Hackathon 2024 - Demonstrating the power of AI in agriculture

## 🚀 Tech Stack
- **Backend**: Flask, Python 3.8+
- **ML/AI**: TensorFlow, Scikit-learn, Google Gemini API
- **Database**: SQLite with centralized context management
- **APIs**: OpenWeather, eNAM, Twilio WhatsApp
- **Frontend**: Vanilla JavaScript, HTML5, CSS3
- **Voice**: Web Speech API (Speech Recognition & Synthesis)

## 📁 Project Structure
\\\
krishi-sahaya/
├── config/          # Configuration and API keys
├── database/        # SQLite schema and context manager
├── models/          # ML models (crop recommendation, disease detection)
├── services/        # External services (weather, location, WhatsApp)
├── engines/         # Core business logic engines
├── api/             # Flask REST API routes
├── frontend/        # HTML, CSS, JavaScript
├── data/            # JSON databases (crops, schemes, NPK)
├── app.py           # Main application entry point
└── requirements.txt # Python dependencies
\\\

## 🛠️ Installation

### Prerequisites
- Python 3.8 or higher
- pip package manager
- Internet connection for API calls

### Setup Steps

1. **Clone the repository**
\\\ash
git clone <your-repo-url>
cd krishi-sahaya
\\\

2. **Install dependencies**
\\\ash
pip install -r requirements.txt
\\\

3. **Run the application**
\\\ash
python app.py
\\\

4. **Access the app**
- Open browser: \http://localhost:5000\
- Mobile-friendly responsive design

## 🌟 Key Features

### 1. Smart Crop Recommendation
- Context-aware suggestions based on:
  - Soil NPK values (regional or tested)
  - Live weather data (temperature, humidity, rainfall)
  - Geographic location and district
  - Historical preferences (reinforcement learning)
- Manual crop entry option for farmer choice

### 2. Disease Detection
- Upload plant image for instant diagnosis
- Confidence score and severity level
- Financial impact calculation (crop value at risk vs treatment cost)
- Detailed treatment plan with action steps
- Demo mode with 5 pre-trained disease scenarios

### 3. Government Schemes
- Automatic eligibility filtering based on:
  - Farm size
  - Location (state/district)
  - Current crop
- Direct links to scheme application portals
- Track claimed schemes

### 4. Live Market Prices
- Real-time mandi prices via eNAM API
- Compare prices across 5 nearby mandis
- Visual indicators (green = above average, red = below)
- Fallback to estimated prices if API unavailable

### 5. Voice Assistant
- **True Voice Interaction**: Speech-to-Speech (not text conversion)
- Powered by Google Gemini AI
- Context-aware responses (knows your crop, location, weather)
- Bilingual support (Kannada & English)
- Smart navigation to app features
- Web Speech API for voice recognition and synthesis

### 6. WhatsApp Alerts
- Weather warnings (heavy rain, extreme temperature)
- Fertilizer application reminders (based on crop stage)
- Disease detection alerts (high confidence cases)
- Market price opportunities

## 📊 Database Schema
- **users**: Farmer profiles
- **user_context**: Centralized state (crop, weather, soil, location)
- **interaction_history**: Reinforcement learning data
- **disease_history**: Disease detection logs
- **schemes_claimed**: Tracked government schemes
- **weather_cache**: 1-hour cached weather data
- **voice_history**: Voice conversation logs

## 🔑 API Endpoints

### Authentication
- \POST /api/auth/register\ - Register new farmer
- \POST /api/auth/login\ - Login with phone number

### Crop Management
- \POST /api/crop/recommend\ - Get crop recommendations
- \POST /api/crop/select\ - Set current crop (supports manual entry)
- \GET /api/crop/encyclopedia/<crop>\ - Get crop details
- \GET /api/crop/progress\ - Get current crop growth progress

### Disease Detection
- \POST /api/disease/detect\ - Upload image for detection
- \GET /api/disease/history\ - Get detection history

### Government Schemes
- \GET /api/schemes/eligible\ - Get eligible schemes
- \POST /api/schemes/claim\ - Mark scheme as claimed

### Market Prices
- \GET /api/market/prices?crop=<name>\ - Get live mandi prices

### Voice Assistant
- \POST /api/voice/query\ - Send voice query
- \GET /api/voice/history\ - Get conversation history

### Dashboard
- \GET /api/dashboard\ - Get aggregated dashboard data

## 🎨 Frontend Features
- Single Page Application (SPA)
- Responsive design (mobile-first)
- Floating voice assistant button
- Real-time loading indicators
- Toast notifications
- Modal dialogs
- Progress bars (linear & circular)

## 🔐 Environment Variables
All API keys are in \config/settings.py\:
- OpenWeather API
- Google Gemini API
- Twilio (WhatsApp)
- eNAM API

**Note**: For production, move these to environment variables or \.env\ file

## 🌍 Regional Focus
- **Primary**: Karnataka (30 districts with NPK data)
- **Expandable**: All-India architecture
- **Demo**: Uses Karnataka farmer persona

## 📈 Machine Learning Models
1. **Crop Recommendation**: Rule-based scoring system with 10 crops
2. **Disease Detection**: Demo mode with image heuristics
3. **Reinforcement Learning**: Personalization based on user interactions

## 🎤 Voice Features
- **Speech Recognition**: Chrome's Web Speech API
- **Speech Synthesis**: Browser's native TTS
- **Languages**: English (en-IN), Kannada (kn-IN)
- **Navigation**: Voice commands trigger page navigation

## 🐛 Known Limitations
- Disease detection uses demo mode (no real CNN model in Git repo)
- eNAM API may have rate limits
- Twilio WhatsApp requires verified phone numbers
- Voice features require Chrome browser

## 🚀 Future Enhancements
- Train real CNN for disease detection
- Add more crops (50+ varieties)
- Integrate satellite imagery for field monitoring
- Add peer-to-peer farmer marketplace
- Multi-state expansion with localized data

## 👥 Contributors
[Your Team Name] - Hackathon 2024

## 📄 License
MIT License

## 🙏 Acknowledgments
- OpenWeather for weather API
- Google Gemini for AI capabilities
- eNAM for mandi price data
- Twilio for WhatsApp integration
- Karnataka Agriculture Department for regional data

---

**Made with ❤️ for Indian Farmers**
