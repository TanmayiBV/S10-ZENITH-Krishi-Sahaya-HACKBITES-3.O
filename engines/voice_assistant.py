# ============================================================
# KRISHI SAHAYA - VOICE ASSISTANT
# Google Gemini-powered conversational AI
# ============================================================

import google.generativeai as genai
from datetime import datetime
import json
import re
from config.settings import API_KEYS, VOICE_CONFIG
from database.schema import context_manager

# Configure Gemini
genai.configure(api_key=API_KEYS['GEMINI_API_KEY'])

class VoiceAssistant:
    def __init__(self):
        self.model = genai.GenerativeModel(VOICE_CONFIG['GEMINI_MODEL'])
        self.conversation_history = {}
        
        self.navigation_keywords = {
            'crop_recommendation': [
                'crop recommendation', 'recommend crop', 'which crop', 'suggest crop',
                'crop suggest', 'what to plant', 'what should i plant',
                'ಬೆಳೆ ಶಿಫಾರಸು', 'ಯಾವ ಬೆಳೆ', 'ಬೆಳೆ ಸೂಚಿಸಿ'
            ],
            'disease_detection': [
                'disease', 'scan plant', 'plant problem', 'leaf issue', 'plant sick',
                'disease detection', 'check disease', 'plant disease',
                'ರೋಗ', 'ಸಸ್ಯ ಸಮಸ್ಯೆ', 'ರೋಗ ಪತ್ತೆ'
            ],
            'market_prices': [
                'price', 'mandi', 'market', 'sell', 'rate', 'cost',
                'market price', 'mandi price', 'how much',
                'ಬೆಲೆ', 'ಮಾರುಕಟ್ಟೆ', 'ದರ', 'ಮಂಡಿ'
            ],
            'schemes': [
                'scheme', 'subsidy', 'government', 'yojana', 'benefit',
                'government scheme', 'farming scheme',
                'ಯೋಜನೆ', 'ಸಬ್ಸಿಡಿ', 'ಸರ್ಕಾರ'
            ],
            'encyclopedia': [
                'information about', 'tell me about', 'details of', 'about crop',
                'crop information', 'how to grow',
                'ಮಾಹಿತಿ', 'ಬಗ್ಗೆ ಹೇಳಿ', 'ಹೇಗೆ ಬೆಳೆಯಬೇಕು'
            ],
            'dashboard': [
                'dashboard', 'home', 'overview', 'main page', 'go back',
                'ಡ್ಯಾಶ್‌ಬೋರ್ಡ್', 'ಮುಖಪುಟ'
            ]
        }
    
    def process_query(self, user_id, query, language='en'):
        print(f\"\\n🎤 Processing: '{query[:50]}...' (lang: {language})\")
        
        try:
            context = context_manager.get_context(user_id)
            
            if not context:
                return self._error_response(language)
            
            # Detect navigation intent
            action = self._detect_navigation(query)
            
            # Build context string
            context_info = self._build_context_string(context)
            
            # Detect if query is in Kannada
            is_kannada = self._is_kannada(query) or language == 'kn'
            response_language = 'Kannada' if is_kannada else 'English'
            
            # Create prompt
            system_prompt = f\"\"\"You are Krishi Sahaya assistant for Karnataka farmers.

USER CONTEXT:
- Name: {context.get('name', 'Farmer')}
- Location: {context.get('district', 'Unknown')}, Karnataka
- Current Crop: {context.get('current_crop', 'None selected')}
- Temperature: {context.get('temperature', 'N/A')}°C
- Farm Size: {context.get('farm_size', 'N/A')} acres

INSTRUCTIONS:
- Keep responses SHORT (2-3 sentences max)
- Be practical and actionable
- Use simple language
- Respond in {response_language}
- Focus on farmer's immediate needs

USER QUERY: {query}

Provide a helpful, SHORT response:\"\"\"

            try:
                response = self.model.generate_content(
                    system_prompt,
                    generation_config=genai.types.GenerationConfig(
                        temperature=VOICE_CONFIG['TEMPERATURE'],
                        max_output_tokens=VOICE_CONFIG['MAX_TOKENS'],
                        candidate_count=1
                    ),
                    request_options={'timeout': 10}
                )
                
                assistant_response = response.text.strip()
                
            except Exception as e:
                print(f\"⚠️ Gemini error: {str(e)}\")
                assistant_response = self._generate_fallback_response(query, context, is_kannada)
                action = self._detect_navigation(query)
            
            # Enhance response with navigation hint
            if action:
                nav_hint = self._get_navigation_hint(action, is_kannada)
                assistant_response += f\"\\n\\n{nav_hint}\"
            
            # Save conversation
            self._save_conversation(user_id, query, assistant_response, language)
            
            # Store in memory
            if user_id not in self.conversation_history:
                self.conversation_history[user_id] = []
            
            self.conversation_history[user_id].append({
                'user': query,
                'assistant': assistant_response,
                'timestamp': datetime.now().isoformat()
            })
            
            print(f\"✅ Response generated: {assistant_response[:50]}...\")
            if action:
                print(f\"🔗 Navigation detected: {action}\")
            
            return {
                'response': assistant_response,
                'language': 'kn' if is_kannada else 'en',
                'action': action,
                'context_used': {
                    'crop': context.get('current_crop'),
                    'district': context.get('district'),
                    'weather': context.get('weather_condition')
                }
            }
            
        except Exception as e:
            print(f\"❌ Voice error: {str(e)}\")
            return self._error_response(language)
    
    def _detect_navigation(self, query):
        query_lower = query.lower()
        
        for action, keywords in self.navigation_keywords.items():
            for keyword in keywords:
                if keyword in query_lower:
                    return action
        
        return None
    
    def _is_kannada(self, text):
        kannada_pattern = re.compile(r'[\u0C80-\u0CFF]')
        return bool(kannada_pattern.search(text))
    
    def _build_context_string(self, context):
        parts = [
            f\"Farmer: {context.get('name', 'Unknown')}\",
            f\"Location: {context.get('district', 'Unknown')}\",
            f\"Current Crop: {context.get('current_crop', 'None')}\"
        ]
        return \" | \".join(parts)
    
    def _generate_fallback_response(self, query, context, is_kannada):
        query_lower = query.lower()
        
        if any(kw in query_lower for kw in ['crop', 'plant', 'grow', 'recommend', 'ಬೆಳೆ']):
            if is_kannada:
                return f\"ನಿಮ್ಮ {context.get('district', 'ಪ್ರದೇಶ')}ದಲ್ಲಿ, ರಾಗಿ, ಜೋಳ ಮತ್ತು ಕಡಲೆಕಾಯಿ ಉತ್ತಮ ಬೆಳೆಗಳು.\"
            else:
                return f\"For {context.get('district', 'your area')}, crops like Ragi, Maize work well.\"
        
        elif any(kw in query_lower for kw in ['disease', 'sick', 'problem', 'ರೋಗ']):
            if is_kannada:
                return \"ನಿಮ್ಮ ಸಸ್ಯದ ಚಿತ್ರವನ್ನು ಅಪ್‌ಲೋಡ್ ಮಾಡಿ, ನಾನು ರೋಗವನ್ನು ಪತ್ತೆಹಚ್ಚುತ್ತೇನೆ.\"
            else:
                return \"Upload a photo of your plant, and I'll detect the disease.\"
        
        else:
            if is_kannada:
                return \"ನಾನು ನಿಮಗೆ ಬೆಳೆ ಶಿಫಾರಸು, ರೋಗ ಪತ್ತೆ, ಮಾರುಕಟ್ಟೆ ಬೆಲೆಗಳಲ್ಲಿ ಸಹಾಯ ಮಾಡಬಲ್ಲೆ.\"
            else:
                return \"I can help with crop recommendations, disease detection, and market prices.\"
    
    def _get_navigation_hint(self, action, is_kannada):
        hints = {
            'crop_recommendation': {
                'en': '→ Opening Crop Recommendations...',
                'kn': '→ ಬೆಳೆ ಶಿಫಾರಸುಗಳನ್ನು ತೆರೆಯಲಾಗುತ್ತಿದೆ...'
            },
            'disease_detection': {
                'en': '→ Opening Disease Detection...',
                'kn': '→ ರೋಗ ಪತ್ತೆಯನ್ನು ತೆರೆಯಲಾಗುತ್ತಿದೆ...'
            },
            'market_prices': {
                'en': '→ Opening Market Prices...',
                'kn': '→ ಮಾರುಕಟ್ಟೆ ಬೆಲೆಗಳನ್ನು ತೆರೆಯಲಾಗುತ್ತಿದೆ...'
            },
            'schemes': {
                'en': '→ Opening Government Schemes...',
                'kn': '→ ಸರ್ಕಾರಿ ಯೋಜನೆಗಳನ್ನು ತೆರೆಯಲಾಗುತ್ತಿದೆ...'
            }
        }
        
        lang = 'kn' if is_kannada else 'en'
        return hints.get(action, {}).get(lang, '')
    
    def _error_response(self, language):
        if language == 'kn':
            return {
                'response': 'ಕ್ಷಮಿಸಿ, ದೋಷ ಎದುರಾಗಿದೆ.',
                'language': 'kn',
                'action': None
            }
        else:
            return {
                'response': 'Sorry, I encountered an error.',
                'language': 'en',
                'action': None
            }
    
    def _save_conversation(self, user_id, query, response, language):
        try:
            conn = context_manager.db._get_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
            INSERT INTO voice_history (user_id, user_query, assistant_response, language)
            VALUES (?, ?, ?, ?)
            ''', (user_id, query, response, language))
            
            conn.commit()
            conn.close()
        except Exception as e:
            print(f\"⚠️ Save conversation error: {str(e)}\")
    
    def get_conversation_history(self, user_id, limit=10):
        try:
            conn = context_manager.db._get_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
            SELECT user_query, assistant_response, language, timestamp
            FROM voice_history
            WHERE user_id = ?
            ORDER BY timestamp DESC
            LIMIT ?
            ''', (user_id, limit))
            
            rows = cursor.fetchall()
            conn.close()
            
            history = []
            for row in rows:
                history.append({
                    'query': row[0],
                    'response': row[1],
                    'language': row[2],
                    'timestamp': row[3]
                })
            
            return history[::-1]
            
        except Exception as e:
            print(f\"⚠️ Get history error: {str(e)}\")
            return []
    
    def clear_conversation(self, user_id):
        if user_id in self.conversation_history:
            del self.conversation_history[user_id]

voice_assistant = VoiceAssistant()
