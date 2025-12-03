# ============================================================
# KRISHI SAHAYA - WHATSAPP ALERT SERVICE
# Twilio-powered WhatsApp notifications
# ============================================================

from twilio.rest import Client
from datetime import datetime, timedelta
from config.settings import API_KEYS, ALERT_CONFIG
from database.schema import context_manager

try:
    twilio_client = Client(
        API_KEYS['TWILIO_ACCOUNT_SID'],
        API_KEYS['TWILIO_AUTH_TOKEN']
    )
    twilio_phone = API_KEYS['TWILIO_PHONE_NUMBER']
    TWILIO_AVAILABLE = True
except Exception as e:
    print(f\"⚠️ Twilio initialization failed: {str(e)}\")
    TWILIO_AVAILABLE = False

class WhatsAppAlertService:
    def __init__(self):
        self.client = twilio_client if TWILIO_AVAILABLE else None
        self.from_number = f\"whatsapp:{twilio_phone}\"
        self.alert_history = {}
    
    def send_alert(self, user_id, message, alert_type='INFO'):
        if not ALERT_CONFIG['ENABLED'] or not self.client:
            print(f\"⚠️ WhatsApp alerts disabled\")
            return False
        
        try:
            context = context_manager.get_context(user_id)
            if not context or not context.get('phone'):
                print(f\"❌ No phone number for user {user_id}\")
                return False
            
            user_phone = context['phone']
            
            if self._is_recent_alert(user_id, alert_type):
                print(f\"⚠️ Alert already sent recently\")
                return False
            
            formatted_message = self._format_message(message, alert_type, context)
            
            message_obj = self.client.messages.create(
                body=formatted_message,
                from_=self.from_number,
                to=f\"whatsapp:{user_phone}\"
            )
            
            self._track_alert(user_id, alert_type)
            
            print(f\"✅ WhatsApp alert sent to {user_phone}\")
            
            return True
            
        except Exception as e:
            print(f\"❌ WhatsApp alert error: {str(e)}\")
            return False
    
    def _format_message(self, message, alert_type, context):
        emoji_map = {
            'WEATHER': '⛈️',
            'DISEASE': '🔬',
            'FERTILIZER': '🌱',
            'MARKET': '💰',
            'SCHEME': '📋',
            'INFO': 'ℹ️'
        }
        
        emoji = emoji_map.get(alert_type, 'ℹ️')
        
        header = f\"{emoji} Krishi Sahaya Alert\\n\"
        footer = f\"\\n\\n🌾 Farmer: {context['name']}\\n📍 Location: {context.get('district', 'Unknown')}\"
        
        return header + message + footer
    
    def _is_recent_alert(self, user_id, alert_type, cooldown_hours=6):
        key = f\"{user_id}_{alert_type}\"
        
        if key in self.alert_history:
            last_sent = self.alert_history[key]
            if datetime.now() - last_sent < timedelta(hours=cooldown_hours):
                return True
        
        return False
    
    def _track_alert(self, user_id, alert_type):
        key = f\"{user_id}_{alert_type}\"
        self.alert_history[key] = datetime.now()

whatsapp_service = WhatsAppAlertService()
