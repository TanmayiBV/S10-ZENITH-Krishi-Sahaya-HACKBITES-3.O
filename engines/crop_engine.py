# ============================================================
# KRISHI SAHAYA - CROP RECOMMENDATION ENGINE
# Context-aware crop recommendation with rule-based scoring
# ============================================================

import numpy as np
import json
from database.schema import context_manager

# Load crop encyclopedia
with open('data/crop_encyclopedia.json', 'r', encoding='utf-8') as f:
    CROP_ENCYCLOPEDIA = json.load(f)

class CropRecommendationEngine:
    def __init__(self):
        self.crop_requirements = {
            'Rice': {
                'soil_types': ['Clay loam', 'Silt loam'],
                'temp_range': (20, 35),
                'rainfall_min': 100,
                'N_range': (200, 280),
                'P_range': (30, 50),
                'K_range': (300, 400),
                'pH_range': (5.5, 7.0),
                'regions': ['Mandya', 'Mysuru', 'Hassan', 'Shivamogga']
            },
            'Ragi': {
                'soil_types': ['Red loamy', 'Sandy loam'],
                'temp_range': (20, 30),
                'rainfall_min': 40,
                'N_range': (180, 240),
                'P_range': (25, 45),
                'K_range': (280, 360),
                'pH_range': (5.0, 7.5),
                'regions': ['Tumakuru', 'Bengaluru Rural', 'Kolar']
            },
            'Maize': {
                'soil_types': ['Well-drained loamy', 'Red loam'],
                'temp_range': (18, 32),
                'rainfall_min': 50,
                'N_range': (200, 260),
                'P_range': (30, 60),
                'K_range': (300, 380),
                'pH_range': (5.5, 7.5),
                'regions': ['Dharwad', 'Belgaum', 'Haveri']
            },
            'Cotton': {
                'soil_types': ['Black cotton soil', 'Black soil'],
                'temp_range': (22, 35),
                'rainfall_min': 70,
                'N_range': (230, 280),
                'P_range': (40, 60),
                'K_range': (340, 400),
                'pH_range': (6.5, 8.0),
                'regions': ['Belagavi', 'Raichur', 'Kalaburagi', 'Vijayapura', 'Bagalkot']
            },
            'Sugarcane': {
                'soil_types': ['Deep loamy', 'Clay loam', 'Black soil'],
                'temp_range': (20, 35),
                'rainfall_min': 150,
                'N_range': (240, 300),
                'P_range': (40, 60),
                'K_range': (340, 400),
                'pH_range': (6.0, 7.5),
                'regions': ['Mandya', 'Belgaum', 'Mysuru']
            },
            'Groundnut': {
                'soil_types': ['Sandy loam', 'Red loam'],
                'temp_range': (20, 30),
                'rainfall_min': 50,
                'N_range': (180, 240),
                'P_range': (35, 55),
                'K_range': (300, 360),
                'pH_range': (6.0, 7.0),
                'regions': ['Tumakuru', 'Chitradurga', 'Davanagere']
            },
            'Sunflower': {
                'soil_types': ['Well-drained loamy', 'Red loam'],
                'temp_range': (20, 30),
                'rainfall_min': 40,
                'N_range': (200, 260),
                'P_range': (40, 65),
                'K_range': (310, 380),
                'pH_range': (6.0, 7.5),
                'regions': ['Haveri', 'Gadag', 'Koppal']
            },
            'Wheat': {
                'soil_types': ['Clay loam', 'Loamy'],
                'temp_range': (10, 25),
                'rainfall_min': 45,
                'N_range': (200, 260),
                'P_range': (30, 50),
                'K_range': (300, 360),
                'pH_range': (6.0, 7.5),
                'regions': ['Dharwad', 'Belagavi', 'Gadag']
            },
            'Tomato': {
                'soil_types': ['Well-drained loamy', 'Red loam'],
                'temp_range': (18, 27),
                'rainfall_min': 40,
                'N_range': (190, 250),
                'P_range': (60, 120),
                'K_range': (300, 380),
                'pH_range': (6.0, 7.0),
                'regions': ['Kolar', 'Chikkaballapur', 'Bengaluru Rural']
            },
            'Potato': {
                'soil_types': ['Sandy loam', 'Loamy'],
                'temp_range': (15, 25),
                'rainfall_min': 50,
                'N_range': (220, 280),
                'P_range': (60, 120),
                'K_range': (320, 400),
                'pH_range': (5.5, 7.0),
                'regions': ['Hassan', 'Chikkamagaluru', 'Kodagu']
            }
        }
    
    def recommend_crops(self, user_id, custom_npk=None):
        print(f\"\\n🌾 Generating REAL crop recommendations for user {user_id}...\")
        
        context = context_manager.get_context(user_id)
        
        if not context:
            return {'error': 'User not found'}
        
        # Get or update weather
        if not context.get('weather_updated_at'):
            from services.location_service import update_user_weather_and_location
            update_user_weather_and_location(user_id, context['latitude'], context['longitude'])
            context = context_manager.get_context(user_id)
        
        # Prepare features
        if custom_npk:
            N, P, K, pH = custom_npk['N'], custom_npk['P'], custom_npk['K'], custom_npk['pH']
            soil_type = custom_npk.get('soil_type', context.get('soil_type', 'Unknown'))
        else:
            N = context.get('nitrogen', 215)
            P = context.get('phosphorus', 35)
            K = context.get('potassium', 320)
            pH = context.get('ph_value', 6.5)
            soil_type = context.get('soil_type', 'Red loamy')
        
        temperature = context.get('temperature', 25)
        humidity = context.get('humidity', 70)
        rainfall = context.get('rainfall', 100)
        district = context.get('district', 'Bengaluru Rural')
        
        print(f\"   Context: N={N}, P={P}, K={K}, pH={pH}, Temp={temperature}°C\")
        print(f\"   Soil: {soil_type}, District: {district}\")
        
        # Calculate suitability scores for each crop
        crop_scores = []
        
        for crop_name, requirements in self.crop_requirements.items():
            score = 0
            reasons = []
            
            # Check soil type match
            if any(req_soil.lower() in soil_type.lower() or soil_type.lower() in req_soil.lower() 
                   for req_soil in requirements['soil_types']):
                score += 25
                reasons.append(\"Soil suitable\")
            
            # Check temperature range
            temp_min, temp_max = requirements['temp_range']
            if temp_min <= temperature <= temp_max:
                score += 20
                reasons.append(\"Temperature optimal\")
            elif abs(temperature - temp_min) < 5 or abs(temperature - temp_max) < 5:
                score += 10
                reasons.append(\"Temperature acceptable\")
            
            # Check rainfall
            if rainfall >= requirements['rainfall_min']:
                score += 15
                reasons.append(\"Rainfall sufficient\")
            elif rainfall >= requirements['rainfall_min'] * 0.7:
                score += 8
            
            # Check NPK ranges
            n_min, n_max = requirements['N_range']
            if n_min <= N <= n_max:
                score += 15
                reasons.append(\"Nitrogen ideal\")
            elif abs(N - n_min) < 30 or abs(N - n_max) < 30:
                score += 8
            
            p_min, p_max = requirements['P_range']
            if p_min <= P <= p_max:
                score += 10
                reasons.append(\"Phosphorus ideal\")
            elif abs(P - p_min) < 10 or abs(P - p_max) < 10:
                score += 5
            
            k_min, k_max = requirements['K_range']
            if k_min <= K <= k_max:
                score += 10
                reasons.append(\"Potassium ideal\")
            elif abs(K - k_min) < 30 or abs(K - k_max) < 30:
                score += 5
            
            # Check pH range
            ph_min, ph_max = requirements['pH_range']
            if ph_min <= pH <= ph_max:
                score += 5
                reasons.append(\"pH optimal\")
            
            # Regional bonus
            if any(region.lower() in district.lower() or district.lower() in region.lower() 
                   for region in requirements['regions']):
                score += 10
                reasons.append(f\"Popular in {district}\")
            
            crop_scores.append({
                'crop_name': crop_name,
                'score': score,
                'reasons': reasons
            })
        
        # Sort by score
        crop_scores.sort(key=lambda x: x['score'], reverse=True)
        
        # Get top 3 crops
        top_3_crops = []
        
        for item in crop_scores[:3]:
            crop_name = item['crop_name']
            crop_info = CROP_ENCYCLOPEDIA.get(crop_name, {})
            
            confidence = min(item['score'] / 100.0, 0.95)
            roi_percentage = self._calculate_roi(crop_name, context, item['score'])
            
            top_3_crops.append({
                'crop_name': crop_name,
                'crop_name_kn': crop_info.get('name_kn', crop_name),
                'confidence': confidence,
                'roi_percentage': roi_percentage,
                'cycle_days': crop_info.get('cycle_days', 120),
                'water_requirement': crop_info.get('water_requirement', 'Moderate'),
                'avg_yield': crop_info.get('avg_yield_per_acre', 'N/A'),
                'market_price': crop_info.get('market_price_range', 'N/A'),
                'suitable_season': crop_info.get('suitable_season', 'N/A'),
                'why_suitable': ', '.join(item['reasons'][:3])
            })
        
        print(f\"✅ Top 3 crops: {', '.join([c['crop_name'] for c in top_3_crops])}\")
        scores_list = [f\"{c['confidence']*100:.0f}%\" for c in top_3_crops]
        print(f\"   Scores: {scores_list}\")
        
        # Track interaction
        context_manager.track_interaction(
            user_id,
            'CROP_RECOMMENDATION',
            'recommend_crops',
            json.dumps({'N': N, 'P': P, 'K': K, 'temp': temperature, 'district': district}),
            json.dumps([c['crop_name'] for c in top_3_crops])
        )
        
        return {
            'recommendations': top_3_crops,
            'context': {
                'district': district,
                'temperature': temperature,
                'humidity': humidity,
                'rainfall': rainfall,
                'soil_type': soil_type
            }
        }
    
    def _calculate_roi(self, crop_name, context, suitability_score):
        base_roi = {
            'Rice': 35, 'Wheat': 40, 'Maize': 45, 'Cotton': 50,
            'Sugarcane': 55, 'Groundnut': 60, 'Sunflower': 58,
            'Tomato': 70, 'Potato': 65, 'Ragi': 38
        }
        
        roi = base_roi.get(crop_name, 40)
        
        if suitability_score >= 80:
            roi += 10
        elif suitability_score >= 60:
            roi += 5
        elif suitability_score < 40:
            roi -= 10
        
        temp = context.get('temperature', 25)
        if temp > 35 or temp < 10:
            roi -= 15
        
        return max(roi, 15)

crop_recommendation_engine = CropRecommendationEngine()
