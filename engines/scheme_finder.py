# ============================================================
# KRISHI SAHAYA - SCHEME FINDER
# Government scheme recommendation based on eligibility
# ============================================================

import json
from database.schema import context_manager

# Load schemes
with open('data/government_schemes.json', 'r', encoding='utf-8') as f:
    GOVERNMENT_SCHEMES = json.load(f)

class SchemeFinderService:
    def get_eligible_schemes(self, user_id):
        print(f\"\\n📋 Finding eligible schemes for user {user_id}...\")
        
        context = context_manager.get_context(user_id)
        
        if not context:
            return {'error': 'User not found'}
        
        eligible_schemes = []
        
        for scheme in GOVERNMENT_SCHEMES:
            if self._is_eligible(context, scheme):
                eligible_schemes.append({
                    'scheme_id': scheme['scheme_id'],
                    'name': scheme['name_en'],
                    'name_kn': scheme['name_kn'],
                    'category': scheme['category'],
                    'benefits': scheme['benefits'],
                    'link': scheme['link']
                })
        
        # Check already claimed schemes
        claimed = context_manager.get_claimed_schemes(user_id)
        claimed_ids = [s['scheme_id'] for s in claimed]
        
        # Mark claimed schemes
        for scheme in eligible_schemes:
            scheme['claimed'] = scheme['scheme_id'] in claimed_ids
        
        print(f\"✅ Found {len(eligible_schemes)} eligible schemes\")
        
        return {'schemes': eligible_schemes}
    
    def _is_eligible(self, context, scheme):
        eligibility = scheme['eligibility']
        
        # State check
        if 'state' in eligibility:
            if context.get('state', '').lower() != eligibility['state'].lower():
                return False
        
        # Farm size check
        if 'min_farm_size' in eligibility:
            if context.get('farm_size', 0) < eligibility['min_farm_size']:
                return False
        
        if 'max_farm_size' in eligibility:
            if context.get('farm_size', 999) > eligibility['max_farm_size']:
                return False
        
        return True

scheme_finder_service = SchemeFinderService()
