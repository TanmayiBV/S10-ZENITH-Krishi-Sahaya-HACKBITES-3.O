# ============================================================
# KRISHI SAHAYA - DISEASE DETECTION ENGINE
# Demo mode with image-based heuristics
# ============================================================

import os
import json
import numpy as np
from PIL import Image
from database.schema import context_manager

# Load demo database
with open('data/demo_disease_database.json', 'r', encoding='utf-8') as f:
    DEMO_DATABASE = json.load(f)

class DiseaseDetectionEngine:
    def __init__(self):
        self.model = None
        self.classes = []
        self.image_size = (128, 128)
        self.demo_mode = True
        self.demo_database = DEMO_DATABASE
    
    def detect_disease(self, image_path, user_id):
        print(f\"\\n🔬 Detecting disease from: {image_path}\")
        
        try:
            filename = os.path.basename(image_path).lower()
            print(f\"   Filename: {filename}\")
            
            demo_key = None
            
            # Check for specific patterns in filename
            if 'healthy' in filename:
                demo_key = 'tomato_healthy'
                print(f\"   ✅ Matched: Healthy Plant\")
            elif ('early' in filename and 'blight' in filename) or ('tomato' in filename and 'early' in filename):
                demo_key = 'tomato_early_blight'
                print(f\"   ✅ Matched: Tomato Early Blight\")
            elif ('corn' in filename and 'northern' in filename) or ('corn' in filename and 'blight' in filename):
                demo_key = 'corn_northern_blight'
                print(f\"   ✅ Matched: Corn Northern Blight\")
            elif ('potato' in filename and 'late' in filename) or ('potato' in filename and 'blight' in filename):
                demo_key = 'potato_late_blight'
                print(f\"   ✅ Matched: Potato Late Blight\")
            elif ('pepper' in filename and 'bacterial' in filename) or ('pepper' in filename and 'spot' in filename):
                demo_key = 'pepper_bacterial_spot'
                print(f\"   ✅ Matched: Pepper Bacterial Spot\")
            else:
                # FALLBACK: Analyze image content
                print(f\"   ⚠️ No filename match, analyzing image content...\")
                
                img = Image.open(image_path).convert('RGB')
                img_small = img.resize((64, 64))
                img_array = np.array(img_small)
                
                avg_r = np.mean(img_array[:, :, 0])
                avg_g = np.mean(img_array[:, :, 1])
                avg_b = np.mean(img_array[:, :, 2])
                variance = np.var(img_array)
                
                print(f\"   Image stats: R={avg_r:.1f}, G={avg_g:.1f}, B={avg_b:.1f}, Var={variance:.1f}\")
                
                if avg_g > 130 and variance < 1000:
                    demo_key = 'tomato_healthy'
                    print(f\"   🔍 Heuristic: Healthy (high green, low variance)\")
                elif avg_g < 100 and avg_r > 80:
                    demo_key = 'potato_late_blight'
                    print(f\"   🔍 Heuristic: Late Blight (dark, red tones)\")
                elif variance > 1500:
                    demo_key = 'pepper_bacterial_spot'
                    print(f\"   🔍 Heuristic: Bacterial Spot (high variance)\")
                elif avg_g > 100 and avg_g < 130:
                    demo_key = 'tomato_early_blight'
                    print(f\"   🔍 Heuristic: Early Blight (medium green)\")
                else:
                    demo_key = 'corn_northern_blight'
                    print(f\"   🔍 Heuristic: Corn Blight (default)\")
            
            # Get detection result from database
            if demo_key and demo_key in self.demo_database:
                data = self.demo_database[demo_key]
                
                result = {
                    'crop': data['crop'],
                    'disease': data['disease'],
                    'confidence': data['confidence'],
                    'severity': data['severity'],
                    'description': data['description'],
                    'financial_impact': data['financial_impact'],
                    'treatment': data['treatment']
                }
                
                # Save to history
                context_manager.add_disease_detection(
                    user_id,
                    result['crop'],
                    result['disease'],
                    result['confidence'],
                    image_path,
                    json.dumps(result['treatment'])
                )
                
                print(f\"✅ Demo detection: {result['disease']} ({result['confidence']*100:.1f}%)\")
                
                return {'detections': [result]}
            else:
                print(f\"❌ No match found for demo key: {demo_key}\")
                return {
                    'detections': [{
                        'crop': 'Unknown Crop',
                        'disease': 'Unable to Identify',
                        'confidence': 0.45,
                        'severity': 'Low',
                        'description': 'Image quality insufficient for accurate detection.',
                        'financial_impact': {
                            'crop_value_at_risk': 0,
                            'treatment_cost': 0,
                            'roi': 0,
                            'message': 'Please retake photo with better lighting'
                        },
                        'treatment': {
                            'chemical': None,
                            'dosage': None,
                            'application': None,
                            'actions': [
                                'Take photo in natural daylight',
                                'Focus on diseased portion of plant',
                                'Ensure image is not blurry',
                                'Consult local agricultural extension officer'
                            ]
                        }
                    }]
                }
                
        except Exception as e:
            print(f\"❌ Detection error: {str(e)}\")
            import traceback
            traceback.print_exc()
            return {'error': f'Detection failed: {str(e)}'}

disease_detection_engine = DiseaseDetectionEngine()
