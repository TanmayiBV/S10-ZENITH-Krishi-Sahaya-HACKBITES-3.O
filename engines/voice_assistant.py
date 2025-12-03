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
