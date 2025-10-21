"""Main entry point for the Alcohol Label Verification Flask application."""

import sys
import os

# Add src to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from flask_app import app

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5001)
