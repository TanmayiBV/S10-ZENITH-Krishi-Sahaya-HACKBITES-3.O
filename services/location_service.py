# ============================================================
# KRISHI SAHAYA - LOCATION SERVICE
# Geolocation and reverse geocoding
# ============================================================

from geopy.geocoders import Nominatim
from geopy.exc import GeocoderTimedOut
import json

# Load regional NPK data
with open('data/regional_npk.json', 'r', encoding='utf-8') as f:
    REGIONAL_NPK = json.load(f)

class LocationService:
    def __init__(self):
        self.geolocator = Nominatim(user_agent=\"krishi_sahaya_v1\")
    
    def get_location_details(self, latitude, longitude):
        print(f\"📍 Reverse geocoding: ({latitude}, {longitude})\")
        
        try:
            location = self.geolocator.reverse(f\"{latitude}, {longitude}\", timeout=10)
            
            if location and location.raw.get('address'):
                address = location.raw['address']
                
                district = (
                    address.get('county') or 
                    address.get('state_district') or 
                    address.get('district') or
                    'Unknown'
                )
                
                state = address.get('state', 'Unknown')
                
                district = district.replace(' district', '').replace(' District', '')
                
                location_data = {
                    'district': district,
                    'state': state,
                    'city': address.get('city') or address.get('town') or address.get('village', ''),
                    'country': address.get('country', 'India'),
                    'full_address': location.address
                }
                
                print(f\"✅ Location: {district}, {state}\")
                
                return location_data
            
            return None
            
        except GeocoderTimedOut:
            print(\"❌ Geocoding timeout\")
            return None
        except Exception as e:
            print(f\"❌ Geocoding error: {str(e)}\")
            return None
    
    def get_npk_for_district(self, district):
        if district in REGIONAL_NPK:
            return REGIONAL_NPK[district]
        
        district_lower = district.lower()
        for key in REGIONAL_NPK.keys():
            if district_lower in key.lower() or key.lower() in district_lower:
                return REGIONAL_NPK[key]
        
        print(f\"⚠️ District '{district}' not in NPK database, using Karnataka average\")
        return {
            'soil_type': 'Red loamy',
            'N': 215,
            'P': 35,
            'K': 320,
            'pH': 6.5
        }

location_service = LocationService()

def update_user_weather_and_location(user_id, latitude, longitude):
    from services.weather_service import weather_service
    from database.schema import context_manager
    
    print(f\"\\n🔄 Updating weather & location for user {user_id}...\")
    
    weather_data = weather_service.get_weather(latitude, longitude)
    location_data = location_service.get_location_details(latitude, longitude)
    npk_data = None
    
    if location_data:
        npk_data = location_service.get_npk_for_district(location_data['district'])
    
    existing_context = context_manager.get_context(user_id)
    
    if weather_data:
        context_manager.update_weather(user_id, weather_data)
    
    if location_data:
        context_manager.update_location(user_id, location_data['district'], location_data['state'])
    
    if npk_data:
        if existing_context is None or not existing_context.get('npk_tested'):
            context_manager.update_soil_data(
                user_id,
                soil_type=npk_data['soil_type'],
                n=npk_data['N'],
                p=npk_data['P'],
                k=npk_data['K'],
                ph=npk_data['pH'],
                tested=False
            )
    
    print(f\"✅ Context updated successfully\")
    
    return {
        'weather': weather_data,
        'location': location_data,
        'npk': npk_data
    }
