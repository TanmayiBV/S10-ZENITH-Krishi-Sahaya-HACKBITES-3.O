#!/usr/bin/env python3
# ============================================================
# KRISHI SAHAYA - MAIN APPLICATION
# Entry point for Flask server
# ============================================================

import os
import sys

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from api.routes import app
from config.settings import APP_CONFIG

if __name__ == '__main__':
    print(\"=\"*80)
    print(\"🌾 KRISHI SAHAYA - Starting Server\")
    print(\"=\"*80)
    print(f\"Host: {APP_CONFIG['HOST']}\")
    print(f\"Port: {APP_CONFIG['PORT']}\")
    print(f\"Debug: {APP_CONFIG['DEBUG']}\")
    print(\"=\"*80)
    
    app.run(
        host=APP_CONFIG['HOST'],
        port=APP_CONFIG['PORT'],
        debug=APP_CONFIG['DEBUG']
    )
