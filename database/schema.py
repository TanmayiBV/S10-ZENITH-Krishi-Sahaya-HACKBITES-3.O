# ============================================================
# KRISHI SAHAYA - DATABASE SCHEMA
# ============================================================

import sqlite3
import json
from datetime import datetime
from typing import Dict, Any, Optional, List
import threading

class DatabaseManager:
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not hasattr(self, 'initialized'):
            from config.settings import FILE_PATHS
            self.db_path = FILE_PATHS['DATABASE_PATH']
            self.conn = None
            self.cursor = None
            self.initialized = True
            self._init_database()
    
    def _get_connection(self):
        return sqlite3.connect(self.db_path, check_same_thread=False)
    
    def _init_database(self):
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # Users table
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT UNIQUE,
            age INTEGER,
            farm_size REAL,
            location_lat REAL,
            location_lon REAL,
            district TEXT,
            state TEXT DEFAULT 'Karnataka',
            language TEXT DEFAULT 'en',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        ''')
        
        # User Context table
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS user_context (
            context_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER UNIQUE,
            latitude REAL,
            longitude REAL,
            district TEXT,
            state TEXT,
            temperature REAL,
            humidity REAL,
            rainfall REAL,
            weather_condition TEXT,
            weather_updated_at TIMESTAMP,
            soil_type TEXT,
            nitrogen REAL,
            phosphorus REAL,
            potassium REAL,
            ph_value REAL,
            npk_tested BOOLEAN DEFAULT 0,
            current_crop TEXT,
            crop_planted_date DATE,
            crop_cycle_days INTEGER,
            days_elapsed INTEGER DEFAULT 0,
            crop_stage TEXT,
            budget REAL,
            previous_crop TEXT,
            expected_roi REAL,
            preferred_crops TEXT,
            interaction_count INTEGER DEFAULT 0,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        )
        ''')
        
        # Interaction history
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS interaction_history (
            interaction_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            interaction_type TEXT,
            feature_name TEXT,
            input_data TEXT,
            output_data TEXT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        )
        ''')
        
        # Disease detection history
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS disease_history (
            detection_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            crop_name TEXT,
            disease_name TEXT,
            confidence REAL,
            image_path TEXT,
            treatment_recommended TEXT,
            detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        )
        ''')
        
        # Schemes claimed
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS schemes_claimed (
            claim_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            scheme_name TEXT,
            scheme_id TEXT,
            claimed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            status TEXT DEFAULT 'claimed',
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        )
        ''')
        
        # Weather cache
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS weather_cache (
            cache_id INTEGER PRIMARY KEY AUTOINCREMENT,
            latitude REAL,
            longitude REAL,
            weather_data TEXT,
            cached_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        ''')
        
        # Voice conversation history
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS voice_history (
            conversation_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            user_query TEXT,
            assistant_response TEXT,
            language TEXT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        )
        ''')
        
        conn.commit()
        conn.close()

# ============================================================
# CENTRAL CONTEXT MANAGER
# ============================================================

class UserContextManager:
    def __init__(self):
        self.db = DatabaseManager()
    
    def create_user(self, name: str, phone: str, age: int, farm_size: float, 
                   latitude: float, longitude: float, language: str = 'en') -> int:
        conn = self.db._get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
            INSERT INTO users (name, phone, age, farm_size, location_lat, location_lon, language)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (name, phone, age, farm_size, latitude, longitude, language))
            
            user_id = cursor.lastrowid
            
            cursor.execute('''
            INSERT INTO user_context (user_id, latitude, longitude)
            VALUES (?, ?, ?)
            ''', (user_id, latitude, longitude))
            
            conn.commit()
            return user_id
        except sqlite3.IntegrityError:
            cursor.execute('SELECT user_id FROM users WHERE phone = ?', (phone,))
            result = cursor.fetchone()
            return result[0] if result else None
        finally:
            conn.close()
    
    def get_context(self, user_id: int) -> Optional[Dict[str, Any]]:
        conn = self.db._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
        SELECT u.*, c.* FROM users u
        LEFT JOIN user_context c ON u.user_id = c.user_id
        WHERE u.user_id = ?
        ''', (user_id,))
        
        row = cursor.fetchone()
        conn.close()
        
        if not row:
            return None
        
        columns = [desc[0] for desc in cursor.description]
        return dict(zip(columns, row))
    
    def update_context(self, user_id: int, **kwargs):
        conn = self.db._get_connection()
        cursor = conn.cursor()
        
        fields = []
        values = []
        for key, value in kwargs.items():
            fields.append(f\"{key} = ?\")
            values.append(value)
        
        if fields:
            fields.append(\"updated_at = CURRENT_TIMESTAMP\")
            values.append(user_id)
            
            query = f\"UPDATE user_context SET {', '.join(fields)} WHERE user_id = ?\"
            cursor.execute(query, values)
            conn.commit()
        
        conn.close()
    
    def update_weather(self, user_id: int, weather_data: Dict[str, Any]):
        self.update_context(
            user_id,
            temperature=weather_data.get('temperature'),
            humidity=weather_data.get('humidity'),
            rainfall=weather_data.get('rainfall', 0),
            weather_condition=weather_data.get('condition'),
            weather_updated_at=datetime.now().isoformat()
        )
    
    def update_location(self, user_id: int, district: str, state: str):
        self.update_context(user_id, district=district, state=state)
    
    def set_current_crop(self, user_id: int, crop_name: str, cycle_days: int):
        self.update_context(
            user_id,
            current_crop=crop_name,
            crop_planted_date=datetime.now().date().isoformat(),
            crop_cycle_days=cycle_days,
            days_elapsed=0,
            crop_stage='Planting'
        )
    
    def update_crop_progress(self, user_id: int):
        context = self.get_context(user_id)
        if not context or not context.get('crop_planted_date'):
            return
        
        planted_date = datetime.fromisoformat(context['crop_planted_date'])
        days_elapsed = (datetime.now().date() - planted_date.date()).days
        cycle_days = context.get('crop_cycle_days', 180)
        
        progress_percent = (days_elapsed / cycle_days) * 100
        if progress_percent < 10:
            stage = 'Planting'
        elif progress_percent < 30:
            stage = 'Germination'
        elif progress_percent < 60:
            stage = 'Vegetative Growth'
        elif progress_percent < 85:
            stage = 'Flowering'
        elif progress_percent < 100:
            stage = 'Maturity'
        else:
            stage = 'Harvest Ready'
        
        self.update_context(user_id, days_elapsed=days_elapsed, crop_stage=stage)
    
    def update_soil_data(self, user_id: int, soil_type: str, n: float, p: float, 
                        k: float, ph: float, tested: bool = True):
        self.update_context(
            user_id,
            soil_type=soil_type,
            nitrogen=n,
            phosphorus=p,
            potassium=k,
            ph_value=ph,
            npk_tested=tested
        )
    
    def track_interaction(self, user_id: int, interaction_type: str, 
                         feature_name: str, input_data: str, output_data: str):
        conn = self.db._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
        INSERT INTO interaction_history 
        (user_id, interaction_type, feature_name, input_data, output_data)
        VALUES (?, ?, ?, ?, ?)
        ''', (user_id, interaction_type, feature_name, input_data, output_data))
        
        cursor.execute('''
        UPDATE user_context SET interaction_count = interaction_count + 1
        WHERE user_id = ?
        ''', (user_id,))
        
        conn.commit()
        conn.close()
    
    def update_preferred_crops(self, user_id: int, crop_name: str):
        context = self.get_context(user_id)
        preferred = json.loads(context.get('preferred_crops') or '{}')
        
        preferred[crop_name] = preferred.get(crop_name, 0) + 1
        
        self.update_context(user_id, preferred_crops=json.dumps(preferred))
    
    def add_disease_detection(self, user_id: int, crop_name: str, disease_name: str,
                            confidence: float, image_path: str, treatment: str):
        conn = self.db._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
        INSERT INTO disease_history 
        (user_id, crop_name, disease_name, confidence, image_path, treatment_recommended)
        VALUES (?, ?, ?, ?, ?, ?)
        ''', (user_id, crop_name, disease_name, confidence, image_path, treatment))
        
        conn.commit()
        conn.close()
    
    def get_disease_history(self, user_id: int, limit: int = 10) -> List[Dict]:
        conn = self.db._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
        SELECT * FROM disease_history
        WHERE user_id = ?
        ORDER BY detected_at DESC
        LIMIT ?
        ''', (user_id, limit))
        
        rows = cursor.fetchall()
        columns = [desc[0] for desc in cursor.description]
        conn.close()
        
        return [dict(zip(columns, row)) for row in rows]
    
    def claim_scheme(self, user_id: int, scheme_name: str, scheme_id: str):
        conn = self.db._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
        INSERT INTO schemes_claimed (user_id, scheme_name, scheme_id)
        VALUES (?, ?, ?)
        ''', (user_id, scheme_name, scheme_id))
        
        conn.commit()
        conn.close()
    
    def get_claimed_schemes(self, user_id: int) -> List[Dict]:
        conn = self.db._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
        SELECT * FROM schemes_claimed
        WHERE user_id = ?
        ORDER BY claimed_at DESC
        ''', (user_id,))
        
        rows = cursor.fetchall()
        columns = [desc[0] for desc in cursor.description]
        conn.close()
        
        return [dict(zip(columns, row)) for row in rows]

context_manager = UserContextManager()
