# ============================================================
# KRISHI SAHAYA - FLASK API ROUTES
# REST API endpoints for all features
# ============================================================

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from werkzeug.utils import secure_filename
import os
import traceback
from functools import wraps
from datetime import datetime

from config.settings import APP_CONFIG, FILE_PATHS
from database.schema import context_manager
from services.location_service import update_user_weather_and_location
from engines.crop_engine import crop_recommendation_engine
from engines.disease_engine import disease_detection_engine
from engines.scheme_finder import scheme_finder_service
from engines.market_analyzer import market_price_analyzer
from engines.rl_engine import rl_engine
from engines.voice_assistant import voice_assistant
from services.whatsapp_service import whatsapp_service

# ============================================================
# FLASK APP INITIALIZATION
# ============================================================

app = Flask(__name__, 
            static_folder=FILE_PATHS['STATIC_FOLDER'],
            template_folder=FILE_PATHS['TEMPLATES_FOLDER'])

app.config['SECRET_KEY'] = APP_CONFIG['SECRET_KEY']
app.config['MAX_CONTENT_LENGTH'] = APP_CONFIG['MAX_CONTENT_LENGTH']
app.config['UPLOAD_FOLDER'] = FILE_PATHS['UPLOAD_FOLDER']

CORS(app, resources={r\"/api/*\": {\"origins\": \"*\"}})

print(\"✅ Flask app initialized\")

# ============================================================
# HELPER FUNCTIONS
# ============================================================

def allowed_file(filename):
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def get_user_id_from_request():
    user_id = request.headers.get('X-User-ID')
    
    if not user_id:
        user_id = request.args.get('user_id')
    
    if not user_id and request.is_json:
        user_id = request.json.get('user_id')
    
    if not user_id:
        user_id = request.form.get('user_id')
    
    return int(user_id) if user_id else None

def require_user_id(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        user_id = get_user_id_from_request()
        if not user_id:
            return jsonify({'error': 'user_id required'}), 400
        return f(user_id, *args, **kwargs)
    return decorated_function

# ============================================================
# 1. AUTHENTICATION ENDPOINTS
# ============================================================

@app.route('/api/auth/register', methods=['POST'])
def register_user():
    try:
        data = request.get_json()
        
        name = data.get('name')
        phone = data.get('phone')
        age = data.get('age', 30)
        farm_size = data.get('farm_size', 2.0)
        latitude = data.get('latitude')
        longitude = data.get('longitude')
        language = data.get('language', 'en')
        
        if not all([name, phone, latitude, longitude]):
            return jsonify({'error': 'Missing required fields'}), 400
        
        user_id = context_manager.create_user(
            name, phone, age, farm_size, latitude, longitude, language
        )
        
        if not user_id:
            return jsonify({'error': 'User already exists'}), 400
        
        update_data = update_user_weather_and_location(user_id, latitude, longitude)
        
        context = context_manager.get_context(user_id)
        
        return jsonify({
            'success': True,
            'user_id': user_id,
            'message': 'User registered successfully',
            'context': {
                'name': context['name'],
                'district': context.get('district', 'Unknown'),
                'state': context.get('state', 'Karnataka'),
                'weather': {
                    'temperature': context.get('temperature'),
                    'humidity': context.get('humidity'),
                    'condition': context.get('weather_condition')
                }
            }
        }), 201
        
    except Exception as e:
        print(f\"❌ Registration error: {str(e)}\")
        return jsonify({'error': str(e)}), 500

@app.route('/api/auth/login', methods=['POST'])
def login_user():
    try:
        data = request.get_json()
        phone = data.get('phone')
        
        if not phone:
            return jsonify({'error': 'Phone number required'}), 400
        
        conn = context_manager.db._get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT user_id FROM users WHERE phone = ?', (phone,))
        result = cursor.fetchone()
        conn.close()
        
        if not result:
            return jsonify({'error': 'User not found'}), 404
        
        user_id = result[0]
        
        context = context_manager.get_context(user_id)
        
        if context.get('latitude') and context.get('longitude'):
            weather_updated = context.get('weather_updated_at')
            if not weather_updated or (datetime.now() - datetime.fromisoformat(weather_updated)).seconds > 3600:
                update_user_weather_and_location(user_id, context['latitude'], context['longitude'])
                context = context_manager.get_context(user_id)
        
        return jsonify({
            'success': True,
            'user_id': user_id,
            'context': context
        }), 200
        
    except Exception as e:
        print(f\"❌ Login error: {str(e)}\")
        return jsonify({'error': str(e)}), 500

# ============================================================
# 2. CROP MANAGEMENT ENDPOINTS
# ============================================================

@app.route('/api/crop/recommend', methods=['POST'])
@require_user_id
def recommend_crops(user_id):
    try:
        data = request.get_json() or {}
        
        custom_npk = None
        if data.get('custom_npk'):
            custom_npk = {
                'N': data['custom_npk'].get('N'),
                'P': data['custom_npk'].get('P'),
                'K': data['custom_npk'].get('K'),
                'pH': data['custom_npk'].get('pH')
            }
            
            context_manager.update_soil_data(
                user_id,
                soil_type=data.get('soil_type', 'Unknown'),
                n=custom_npk['N'],
                p=custom_npk['P'],
                k=custom_npk['K'],
                ph=custom_npk['pH'],
                tested=True
            )
        
        result = crop_recommendation_engine.recommend_crops(user_id, custom_npk)
        
        if 'recommendations' in result:
            result['recommendations'] = rl_engine.get_personalized_recommendations(
                user_id, result['recommendations']
            )
        
        return jsonify(result), 200
        
    except Exception as e:
        print(f\"❌ Crop recommendation error: {str(e)}\")
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/api/crop/select', methods=['POST'])
@require_user_id
def select_crop(user_id):
    try:
        data = request.get_json()
        crop_name = data.get('crop_name')
        
        if not crop_name:
            return jsonify({'error': 'crop_name required'}), 400
        
        import json
        with open('data/crop_encyclopedia.json', 'r', encoding='utf-8') as f:
            CROP_ENCYCLOPEDIA = json.load(f)
        
        crop_info = CROP_ENCYCLOPEDIA.get(crop_name, {})
        cycle_days = crop_info.get('cycle_days', 120)
        
        context_manager.set_current_crop(user_id, crop_name, cycle_days)
        
        rl_engine.learn_from_selection(user_id, crop_name)
        
        context_manager.track_interaction(
            user_id,
            'CROP_SELECTION',
            'select_crop',
            crop_name,
            json.dumps({'crop': crop_name, 'cycle': cycle_days})
        )
        
        return jsonify({
            'success': True,
            'message': f'Crop {crop_name} selected successfully',
            'crop_info': {
                'name': crop_name,
                'name_kn': crop_info.get('name_kn', crop_name),
                'cycle_days': cycle_days,
                'planted_date': datetime.now().date().isoformat()
            }
        }), 200
        
    except Exception as e:
        print(f\"❌ Crop selection error: {str(e)}\")
        return jsonify({'error': str(e)}), 500

@app.route('/api/crop/encyclopedia/<crop_name>', methods=['GET'])
def get_crop_encyclopedia(crop_name):
    try:
        import json
        with open('data/crop_encyclopedia.json', 'r', encoding='utf-8') as f:
            CROP_ENCYCLOPEDIA = json.load(f)
        
        language = request.args.get('language', 'en')
        
        crop_data = CROP_ENCYCLOPEDIA.get(crop_name)
        
        if not crop_data:
            for key in CROP_ENCYCLOPEDIA.keys():
                if key.lower() == crop_name.lower():
                    crop_data = CROP_ENCYCLOPEDIA[key]
                    break
        
        if not crop_data:
            return jsonify({'error': f'Crop {crop_name} not found'}), 404
        
        response = {
            'crop_name': crop_name if language == 'en' else crop_data.get('name_kn', crop_name),
            'cycle_days': crop_data['cycle_days'],
            'water_requirement': crop_data['water_requirement'],
            'soil_type': crop_data['soil_type'],
            'fertilizer_schedule': crop_data['fertilizer_schedule'],
            'avg_yield_per_acre': crop_data['avg_yield_per_acre'],
            'market_price_range': crop_data['market_price_range'],
            'suitable_season': crop_data['suitable_season'],
            'diseases': crop_data['diseases'],
            'description': crop_data[f'description_{language}']
        }
        
        return jsonify(response), 200
        
    except Exception as e:
        print(f\"❌ Encyclopedia error: {str(e)}\")
        return jsonify({'error': str(e)}), 500

@app.route('/api/crop/progress', methods=['GET'])
@require_user_id
def get_crop_progress(user_id):
    try:
        context_manager.update_crop_progress(user_id)
        
        context = context_manager.get_context(user_id)
        
        if not context.get('current_crop'):
            return jsonify({'error': 'No crop selected'}), 404
        
        return jsonify({
            'crop_name': context['current_crop'],
            'planted_date': context.get('crop_planted_date'),
            'cycle_days': context.get('crop_cycle_days', 120),
            'days_elapsed': context.get('days_elapsed', 0),
            'crop_stage': context.get('crop_stage', 'Unknown'),
            'progress_percentage': round((context.get('days_elapsed', 0) / context.get('crop_cycle_days', 120)) * 100, 1)
        }), 200
        
    except Exception as e:
        print(f\"❌ Crop progress error: {str(e)}\")
        return jsonify({'error': str(e)}), 500

# ============================================================
# 3. DISEASE DETECTION ENDPOINTS
# ============================================================

@app.route('/api/disease/detect', methods=['POST'])
def detect_disease():
    try:
        user_id = get_user_id_from_request()
        if not user_id:
            return jsonify({'error': 'user_id required'}), 400
        
        if 'image' not in request.files:
            return jsonify({'error': 'No image file provided'}), 400
        
        file = request.files['image']
        
        if file.filename == '':
            return jsonify({'error': 'Empty filename'}), 400
        
        if file and allowed_file(file.filename):
            filename = secure_filename(f\"disease_{user_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg\")
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            
            result = disease_detection_engine.detect_disease(filepath, user_id)
            
            if 'detections' in result and result['detections']:
                import json
                context_manager.track_interaction(
                    user_id,
                    'DISEASE_DETECTION',
                    'detect_disease',
                    filename,
                    json.dumps(result['detections'][0])
                )
            
            return jsonify(result), 200
        else:
            return jsonify({'error': 'Invalid file type'}), 400
        
    except Exception as e:
        print(f\"❌ Disease detection error: {str(e)}\")
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/api/disease/history', methods=['GET'])
@require_user_id
def get_disease_history(user_id):
    try:
        limit = request.args.get('limit', 10, type=int)
        
        history = context_manager.get_disease_history(user_id, limit)
        
        return jsonify({'history': history}), 200
        
    except Exception as e:
        print(f\"❌ Disease history error: {str(e)}\")
        return jsonify({'error': str(e)}), 500

# ============================================================
# 4. GOVERNMENT SCHEMES ENDPOINTS
# ============================================================

@app.route('/api/schemes/eligible', methods=['GET'])
@require_user_id
def get_eligible_schemes(user_id):
    try:
        language = request.args.get('language', 'en')
        
        result = scheme_finder_service.get_eligible_schemes(user_id)
        
        return jsonify(result), 200
        
    except Exception as e:
        print(f\"❌ Schemes error: {str(e)}\")
        return jsonify({'error': str(e)}), 500

@app.route('/api/schemes/claim', methods=['POST'])
@require_user_id
def claim_scheme(user_id):
    try:
        data = request.get_json()
        scheme_id = data.get('scheme_id')
        scheme_name = data.get('scheme_name')
        
        if not scheme_id or not scheme_name:
            return jsonify({'error': 'scheme_id and scheme_name required'}), 400
        
        context_manager.claim_scheme(user_id, scheme_name, scheme_id)
        
        import json
        context_manager.track_interaction(
            user_id,
            'SCHEME_CLAIM',
            'claim_scheme',
            scheme_id,
            scheme_name
        )
        
        return jsonify({
            'success': True,
            'message': f'Scheme {scheme_name} marked as claimed'
        }), 200
        
    except Exception as e:
        print(f\"❌ Scheme claim error: {str(e)}\")
        return jsonify({'error': str(e)}), 500

@app.route('/api/schemes/claimed', methods=['GET'])
@require_user_id
def get_claimed_schemes(user_id):
    try:
        schemes = context_manager.get_claimed_schemes(user_id)
        
        return jsonify({'schemes': schemes}), 200
        
    except Exception as e:
        print(f\"❌ Claimed schemes error: {str(e)}\")
        return jsonify({'error': str(e)}), 500

# ============================================================
# 5. MARKET PRICES ENDPOINTS
# ============================================================

@app.route('/api/market/prices', methods=['GET'])
def get_market_prices():
    try:
        crop_name = request.args.get('crop')
        district = request.args.get('district')
        user_id = get_user_id_from_request()
        
        if not crop_name:
            return jsonify({'error': 'crop parameter required'}), 400
        
        if user_id and not district:
            context = context_manager.get_context(user_id)
            district = context.get('district') if context else None
        
        result = market_price_analyzer.get_mandi_prices(crop_name, district)
        
        if user_id:
            import json
            context_manager.track_interaction(
                user_id,
                'MARKET_PRICE',
                'get_prices',
                crop_name,
                json.dumps(result.get('prices', [])[:2])
            )
        
        return jsonify(result), 200
        
    except Exception as e:
        print(f\"❌ Market prices error: {str(e)}\")
        return jsonify({'error': str(e)}), 500

# ============================================================
# 6. VOICE ASSISTANT ENDPOINTS
# ============================================================

@app.route('/api/voice/query', methods=['POST'])
@require_user_id
def voice_query(user_id):
    try:
        data = request.get_json()
        
        query = data.get('query')
        language = data.get('language', 'en')
        
        if not query:
            return jsonify({'error': 'query required'}), 400
        
        result = voice_assistant.process_query(user_id, query, language)
        
        return jsonify(result), 200
        
    except Exception as e:
        print(f\"❌ Voice query error: {str(e)}\")
        return jsonify({'error': str(e)}), 500

@app.route('/api/voice/history', methods=['GET'])
@require_user_id
def voice_history(user_id):
    try:
        limit = request.args.get('limit', 10, type=int)
        
        history = voice_assistant.get_conversation_history(user_id, limit)
        
        return jsonify({'history': history}), 200
        
    except Exception as e:
        print(f\"❌ Voice history error: {str(e)}\")
        return jsonify({'error': str(e)}), 500

# ============================================================
# 7. DASHBOARD ENDPOINT
# ============================================================

@app.route('/api/dashboard', methods=['GET'])
@require_user_id
def get_dashboard(user_id):
    try:
        context = context_manager.get_context(user_id)
        
        if not context:
            return jsonify({'error': 'User not found'}), 404
        
        context_manager.update_crop_progress(user_id)
        context = context_manager.get_context(user_id)
        
        from services.weather_service import weather_service
        weather_alerts = []
        if context.get('temperature'):
            weather_data = {
                'temperature': context['temperature'],
                'humidity': context['humidity'],
                'rainfall': context.get('rainfall', 0)
            }
            weather_alerts = weather_service.get_weather_alerts(weather_data)
        
        schemes_result = scheme_finder_service.get_eligible_schemes(user_id)
        eligible_schemes_count = len(schemes_result.get('schemes', []))
        
        recent_diseases = context_manager.get_disease_history(user_id, 3)
        
        dashboard_data = {
            'user': {
                'name': context['name'],
                'farm_size': context.get('farm_size'),
                'district': context.get('district'),
                'state': context.get('state')
            },
            'weather': {
                'temperature': context.get('temperature'),
                'humidity': context.get('humidity'),
                'condition': context.get('weather_condition'),
                'alerts': weather_alerts
            },
            'current_crop': {
                'name': context.get('current_crop'),
                'planted_date': context.get('crop_planted_date'),
                'days_elapsed': context.get('days_elapsed', 0),
                'cycle_days': context.get('crop_cycle_days', 120),
                'stage': context.get('crop_stage'),
                'progress_percentage': round((context.get('days_elapsed', 0) / context.get('crop_cycle_days', 120)) * 100, 1)
            } if context.get('current_crop') else None,
            'alerts': {
                'disease_scan_reminder': context.get('days_elapsed', 0) % 7 == 0,
                'weather_alerts': weather_alerts,
                'scheme_count': eligible_schemes_count
            },
            'recent_diseases': recent_diseases,
            'stats': {
                'interaction_count': context.get('interaction_count', 0),
                'diseases_detected': len(recent_diseases)
            }
        }
        
        return jsonify(dashboard_data), 200
        
    except Exception as e:
        print(f\"❌ Dashboard error: {str(e)}\")
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

# ============================================================
# 8. UTILITY ENDPOINTS
# ============================================================

@app.route('/api/health', methods=['GET'])
def health_check():
    return jsonify({
        'status': 'healthy',
        'service': 'Krishi Sahaya API',
        'version': '1.0'
    }), 200

@app.route('/')
def serve_index():
    return send_from_directory(FILE_PATHS['TEMPLATES_FOLDER'], 'index.html')

@app.route('/<path:path>')
def serve_static(path):
    try:
        return send_from_directory(FILE_PATHS['STATIC_FOLDER'], path)
    except:
        return send_from_directory(FILE_PATHS['TEMPLATES_FOLDER'], path)

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500

print(\"✅ All API routes configured\")
