# ============================================================
# KRISHI SAHAYA - WEATHER SERVICE
# OpenWeather API integration with caching
# ============================================================

import requests
from datetime import datetime, timedelta
import json
from config.settings import API_KEYS, WEATHER_CONFIG, ALERT_CONFIG
from database.schema import DatabaseManager

class WeatherService:
    def __init__(self):
        self.api_key = API_KEYS['OPENWEATHER_API_KEY']
        self.base_url = WEATHER_CONFIG['BASE_URL']
        self.cache_duration = WEATHER_CONFIG['CACHE_DURATION']
        self.db = DatabaseManager()
    
    def get_weather(self, latitude, longitude):
        # Check cache first
        cached_data = self._get_cached_weather(latitude, longitude)
        if cached_data:
            print(f\"🔄 Using cached weather data\")
            return cached_data
        
        # Fetch from API
        print(f\"🌐 Fetching live weather data...\")
        
        try:
            params = {
                'lat': latitude,
                'lon': longitude,
                'appid': self.api_key,
                'units': 'metric'
            }
            
            response = requests.get(self.base_url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            
            weather_data = {
                'temperature': data['main']['temp'],
                'feels_like': data['main']['feels_like'],
                'temp_min': data['main']['temp_min'],
                'temp_max': data['main']['temp_max'],
                'humidity': data['main']['humidity'],
                'pressure': data['main']['pressure'],
                'condition': data['weather'][0]['main'],
                'description': data['weather'][0]['description'],
                'icon': data['weather'][0]['icon'],
                'wind_speed': data['wind']['speed'],
                'clouds': data['clouds']['all'],
                'rainfall': data.get('rain', {}).get('1h', 0),
                'visibility': data.get('visibility', 0),
                'timestamp': datetime.now().isoformat()
            }
            
            self._cache_weather(latitude, longitude, weather_data)
            
            print(f\"✅ Weather fetched: {weather_data['temperature']}°C, {weather_data['condition']}\")
            
            return weather_data
            
        except requests.exceptions.RequestException as e:
            print(f\"❌ Weather API error: {str(e)}\")
            return None
    
    def _get_cached_weather(self, latitude, longitude):
        conn = self.db._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
        SELECT weather_data, cached_at FROM weather_cache
        WHERE latitude = ? AND longitude = ?
        ORDER BY cached_at DESC
        LIMIT 1
        ''', (latitude, longitude))
        
        result = cursor.fetchone()
        conn.close()
        
        if not result:
            return None
        
        weather_json, cached_at = result
        cached_time = datetime.fromisoformat(cached_at)
        
        if datetime.now() - cached_time < timedelta(seconds=self.cache_duration):
            return json.loads(weather_json)
        
        return None
    
    def _cache_weather(self, latitude, longitude, weather_data):
        conn = self.db._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
        INSERT INTO weather_cache (latitude, longitude, weather_data)
        VALUES (?, ?, ?)
        ''', (latitude, longitude, json.dumps(weather_data)))
        
        conn.commit()
        conn.close()
    
    def get_weather_alerts(self, weather_data):
        alerts = []
        
        if weather_data['rainfall'] > ALERT_CONFIG['WEATHER_ALERT_THRESHOLD']['HEAVY_RAIN']:
            alerts.append({
                'type': 'HEAVY_RAIN',
                'severity': 'HIGH',
                'message': f\"Heavy rainfall alert: {weather_data['rainfall']}mm expected\"
            })
        
        if weather_data['temperature'] > ALERT_CONFIG['WEATHER_ALERT_THRESHOLD']['HIGH_TEMP']:
            alerts.append({
                'type': 'HIGH_TEMPERATURE',
                'severity': 'MEDIUM',
                'message': f\"High temperature alert: {weather_data['temperature']}°C\"
            })
        
        if weather_data['temperature'] < ALERT_CONFIG['WEATHER_ALERT_THRESHOLD']['LOW_TEMP']:
            alerts.append({
                'type': 'LOW_TEMPERATURE',
                'severity': 'MEDIUM',
                'message': f\"Low temperature alert: {weather_data['temperature']}°C\"
            })
        
        return alerts

weather_service = WeatherService()
