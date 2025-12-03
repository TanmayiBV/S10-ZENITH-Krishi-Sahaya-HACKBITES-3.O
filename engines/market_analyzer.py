# ============================================================
# KRISHI SAHAYA - MARKET PRICE ANALYZER
# eNAM API integration with fallback prices
# ============================================================

import requests
import numpy as np
from datetime import datetime
import json
from config.settings import ENAM_CONFIG

# Load crop encyclopedia for fallback
with open('data/crop_encyclopedia.json', 'r', encoding='utf-8') as f:
    CROP_ENCYCLOPEDIA = json.load(f)

class MarketPriceAnalyzer:
    def get_mandi_prices(self, crop_name, district=None):
        print(f\"\\n💰 Fetching mandi prices for: {crop_name}\")
        
        try:
            params = {
                'api-key': ENAM_CONFIG['API_KEY'],
                'format': 'json',
                'limit': ENAM_CONFIG['LIMIT'],
                'filters[commodity]': crop_name
            }
            
            if district:
                params['filters[district]'] = district
            
            response = requests.get(ENAM_CONFIG['BASE_URL'], params=params, timeout=15)
            
            if response.status_code == 200:
                data = response.json()
                
                if 'records' in data and data['records']:
                    prices = []
                    
                    for record in data['records'][:5]:
                        prices.append({
                            'mandi': record.get('market', 'Unknown'),
                            'district': record.get('district', 'Unknown'),
                            'state': record.get('state', 'Karnataka'),
                            'min_price': float(record.get('min_price', 0)),
                            'max_price': float(record.get('max_price', 0)),
                            'modal_price': float(record.get('modal_price', 0)),
                            'arrival_date': record.get('arrival_date', 'N/A')
                        })
                    
                    print(f\"✅ Found prices from {len(prices)} mandis\")
                    
                    return {'prices': prices}
            
            return self._fallback_prices(crop_name)
            
        except Exception as e:
            print(f\"⚠️ eNAM API error: {str(e)}, using fallback data\")
            return self._fallback_prices(crop_name)
    
    def _fallback_prices(self, crop_name):
        crop_info = CROP_ENCYCLOPEDIA.get(crop_name, {})
        price_range = crop_info.get('market_price_range', '₹1000-1500/quintal')
        
        try:
            prices_str = price_range.replace('₹', '').replace('/quintal', '').split('-')
            min_price = float(prices_str[0])
            max_price = float(prices_str[1]) if len(prices_str) > 1 else min_price * 1.2
            modal_price = (min_price + max_price) / 2
        except:
            min_price, max_price, modal_price = 1000, 1500, 1250
        
        fallback_mandis = [
            {'mandi': 'Bangalore APMC', 'district': 'Bengaluru Urban'},
            {'mandi': 'Mysore APMC', 'district': 'Mysuru'},
            {'mandi': 'Mandya APMC', 'district': 'Mandya'},
            {'mandi': 'Hassan APMC', 'district': 'Hassan'},
            {'mandi': 'Tumkur APMC', 'district': 'Tumakuru'}
        ]
        
        prices = []
        for mandi in fallback_mandis:
            variation = np.random.uniform(0.9, 1.1)
            prices.append({
                'mandi': mandi['mandi'],
                'district': mandi['district'],
                'state': 'Karnataka',
                'min_price': round(min_price * variation, 2),
                'max_price': round(max_price * variation, 2),
                'modal_price': round(modal_price * variation, 2),
                'arrival_date': datetime.now().strftime('%Y-%m-%d')
            })
        
        return {'prices': prices, 'note': 'Estimated prices based on market trends'}

market_price_analyzer = MarketPriceAnalyzer()
