# ============================================================
# KRISHI SAHAYA - REINFORCEMENT LEARNING ENGINE
# Personalization based on user interaction history
# ============================================================

import json
from config.settings import RL_CONFIG
from database.schema import context_manager

class ReinforcementLearningEngine:
    def get_personalized_recommendations(self, user_id, base_recommendations):
        context = context_manager.get_context(user_id)
        
        if not context or context.get('interaction_count', 0) < RL_CONFIG['MIN_INTERACTIONS_FOR_PERSONALIZATION']:
            return base_recommendations
        
        preferred_crops = json.loads(context.get('preferred_crops') or '{}')
        
        if not preferred_crops:
            return base_recommendations
        
        # Boost scores for preferred crops
        for rec in base_recommendations:
            crop_name = rec['crop_name']
            if crop_name in preferred_crops:
                preference_count = preferred_crops[crop_name]
                boost = min(preference_count * RL_CONFIG['PREFERENCE_WEIGHT'], 0.15)
                rec['confidence'] = min(rec['confidence'] + boost, 1.0)
                rec['personalized'] = True
        
        # Re-sort by confidence
        base_recommendations.sort(key=lambda x: x['confidence'], reverse=True)
        
        print(f\"✅ Applied personalization based on {len(preferred_crops)} crop preferences\")
        
        return base_recommendations
    
    def learn_from_selection(self, user_id, crop_name):
        context_manager.update_preferred_crops(user_id, crop_name)

rl_engine = ReinforcementLearningEngine()
