"""Flask application for alcohol label verification."""

import os
import base64
import io
import logging
from flask import Flask, render_template, request, jsonify
import numpy as np
from PIL import Image
import cv2

from ocr_engine import OCREngine
from label_verifier import AlcoholLabelVerifier, ComplianceStatus
from image_processor import ImageProcessor

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Get the parent directory (project root)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Initialize Flask app with correct template and static folders
app = Flask(__name__,
            template_folder=os.path.join(BASE_DIR, 'templates'),
            static_folder=os.path.join(BASE_DIR, 'static'))

# Configuration
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'bmp', 'tiff'}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB

# Initialize components
ocr_engine = OCREngine()
verifier = AlcoholLabelVerifier()
image_processor = ImageProcessor()


def allowed_file(filename):
    """Check if file extension is allowed."""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def encode_image_to_base64(image_array):
    """Convert numpy array to base64 string for display."""
    try:
        # Convert BGR to RGB if needed
        if len(image_array.shape) == 3 and image_array.shape[2] == 3:
            image_rgb = cv2.cvtColor(image_array, cv2.COLOR_BGR2RGB)
        else:
            image_rgb = image_array
        
        # Convert to PIL Image
        pil_image = Image.fromarray(image_rgb)
        
        # Convert to base64
        buffer = io.BytesIO()
        pil_image.save(buffer, format='PNG')
        img_str = base64.b64encode(buffer.getvalue()).decode()
        
        return f"data:image/png;base64,{img_str}"
    except Exception as e:
        logger.error(f"Error encoding image: {e}")
        return None


@app.route('/')
def index():
    """Main page."""
    return render_template('index.html')


@app.route('/upload', methods=['POST'])
def upload_file():
    """Handle file upload and processing."""
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file uploaded'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        if not allowed_file(file.filename):
            return jsonify({'error': 'Invalid file type. Please upload PNG, JPG, JPEG, GIF, BMP, or TIFF.'}), 400
        
        # Check file size
        file.seek(0, 2)  # Seek to end
        file_size = file.tell()
        file.seek(0)  # Reset to beginning
        
        if file_size > MAX_FILE_SIZE:
            return jsonify({'error': 'File too large. Maximum size is 10MB.'}), 400
        
        # Read image directly into memory
        image_bytes = file.read()
        image = image_processor.load_image_from_bytes(image_bytes)
        
        if image is None:
            return jsonify({'error': 'Could not load image'}), 400
        
        # Process image (no need to save to disk)
        logger.info("Processing image...")
        
        # Extract text using OCR
        ocr_results = ocr_engine.extract_text(image)
        
        # Filter results by confidence (default threshold)
        confidence_threshold = float(request.form.get('confidence_threshold', 0.3))
        filtered_results = [
            result for result in ocr_results 
            if result['confidence'] >= confidence_threshold
        ]
        
        # Get full text
        full_text = ocr_engine.get_full_text(filtered_results)
        
        # Get form data for comparison
        form_data = {
            'brand_name': request.form.get('brand_name', '').strip(),
            'product_type': request.form.get('product_type', '').strip(),
            'alcohol_content': request.form.get('alcohol_content', '').strip(),
            'net_contents': request.form.get('net_contents', '').strip()
        }
        
        # Debug: Log form data
        logger.info(f"Form data received: {form_data}")
        logger.info(f"All form keys: {list(request.form.keys())}")
        
        # Verify label compliance by comparing form data vs label
        verification_result = verifier.verify_label(full_text, filtered_results, form_data)
        
        # Create visualization
        vis_image = image_processor.create_visualization(image, filtered_results)
        
        # Encode images for display
        original_image_b64 = encode_image_to_base64(image)
        vis_image_b64 = encode_image_to_base64(vis_image) if vis_image is not None else None
        
        # Prepare response data (OCR results should already be JSON serializable)
        response_data = {
            'success': True,
            'original_image': original_image_b64,
            'visualization_image': vis_image_b64,
            'ocr_results': filtered_results,
            'full_text': str(full_text),
            'verification': {
                'status': str(verification_result.status.value),
                'issues': [str(issue) for issue in verification_result.issues],
                'warnings': [str(warning) for warning in verification_result.warnings],
                'extracted_info': {str(k): str(v) for k, v in verification_result.extracted_info.items()},
                'confidence_score': float(verification_result.confidence_score),
                'field_comparisons': verification_result.field_comparisons or {}
            },
            'form_data': form_data
        }
        
        return jsonify(response_data)
        
    except Exception as e:
        logger.error(f"Error processing file: {e}")
        return jsonify({'error': f'Processing error: {str(e)}'}), 500


@app.route('/api/process', methods=['POST'])
def api_process():
    """API endpoint for processing images."""
    return upload_file()


@app.errorhandler(413)
def too_large(e):
    """Handle file too large error."""
    return jsonify({'error': 'File too large. Maximum size is 10MB.'}), 413


@app.errorhandler(404)
def not_found(e):
    """Handle 404 errors."""
    return render_template('404.html'), 404


@app.errorhandler(500)
def internal_error(e):
    """Handle 500 errors."""
    return render_template('500.html'), 500


if __name__ == '__main__':
    import time
    app.run(debug=True, host='0.0.0.0', port=5000)
