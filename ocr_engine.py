"""OCR Engine for extracting text from alcohol labels."""

import cv2
import numpy as np
import easyocr
import pytesseract
from PIL import Image
from typing import List, Dict, Tuple, Optional
import logging

logger = logging.getLogger(__name__)


class OCREngine:
    """OCR engine that combines multiple OCR methods for robust text extraction."""
    
    def __init__(self):
        """Initialize the OCR engine with EasyOCR and Tesseract."""
        try:
            self.easyocr_reader = easyocr.Reader(['en'])
            logger.info("EasyOCR initialized successfully")
        except Exception as e:
            logger.warning(f"Failed to initialize EasyOCR: {e}")
            self.easyocr_reader = None
        
        # Configure Tesseract
        self.tesseract_config = '--oem 3 --psm 6 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789%.,()[]{}:;!?@#$%^&*+-=<>/\\|`~_'
    
    def preprocess_image(self, image: np.ndarray) -> np.ndarray:
        """Preprocess image for better OCR results."""
        # Convert to grayscale
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image.copy()
        
        # Apply denoising
        denoised = cv2.fastNlMeansDenoising(gray)
        
        # Apply adaptive thresholding
        thresh = cv2.adaptiveThreshold(
            denoised, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2
        )
        
        # Morphological operations to clean up
        kernel = np.ones((1, 1), np.uint8)
        cleaned = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)
        
        return cleaned
    
    def extract_text_easyocr(self, image: np.ndarray) -> List[Dict]:
        """Extract text using EasyOCR."""
        if self.easyocr_reader is None:
            return []
        
        try:
            results = self.easyocr_reader.readtext(image)
            return [
                {
                    'text': str(result[1]),
                    'confidence': float(result[2]),
                    'bbox': [[float(point[0]), float(point[1])] for point in result[0]],
                    'method': 'easyocr'
                }
                for result in results
            ]
        except Exception as e:
            logger.error(f"EasyOCR extraction failed: {e}")
            return []
    
    def extract_text_tesseract(self, image: np.ndarray) -> List[Dict]:
        """Extract text using Tesseract OCR."""
        try:
            # Get detailed data from Tesseract
            data = pytesseract.image_to_data(
                image, config=self.tesseract_config, output_type=pytesseract.Output.DICT
            )
            
            results = []
            n_boxes = len(data['text'])
            
            for i in range(n_boxes):
                text = data['text'][i].strip()
                conf = int(data['conf'][i])
                
                if conf > 30 and text:  # Filter out low confidence and empty text
                    x, y, w, h = int(data['left'][i]), int(data['top'][i]), int(data['width'][i]), int(data['height'][i])
                    results.append({
                        'text': str(text),
                        'confidence': float(conf / 100.0),
                        'bbox': [[float(x), float(y)], [float(x + w), float(y)], [float(x + w), float(y + h)], [float(x), float(y + h)]],
                        'method': 'tesseract'
                    })
            
            return results
        except Exception as e:
            logger.error(f"Tesseract extraction failed: {e}")
            return []
    
    def extract_text(self, image: np.ndarray) -> List[Dict]:
        """Extract text from image using multiple OCR methods."""
        # Preprocess image
        processed_image = self.preprocess_image(image)
        
        # Extract text using both methods
        easyocr_results = self.extract_text_easyocr(image)
        tesseract_results = self.extract_text_tesseract(processed_image)
        
        # Combine and deduplicate results
        all_results = easyocr_results + tesseract_results
        
        # Simple deduplication based on text similarity
        unique_results = []
        for result in all_results:
            is_duplicate = False
            for existing in unique_results:
                if self._text_similarity(result['text'], existing['text']) > 0.8:
                    # Keep the one with higher confidence
                    if result['confidence'] > existing['confidence']:
                        unique_results.remove(existing)
                        unique_results.append(result)
                    is_duplicate = True
                    break
            
            if not is_duplicate:
                unique_results.append(result)
        
        return unique_results
    
    def _text_similarity(self, text1: str, text2: str) -> float:
        """Calculate similarity between two text strings."""
        text1 = text1.lower().strip()
        text2 = text2.lower().strip()
        
        if text1 == text2:
            return 1.0
        
        # Simple character-based similarity
        if len(text1) == 0 or len(text2) == 0:
            return 0.0
        
        common_chars = sum(1 for c in text1 if c in text2)
        return common_chars / max(len(text1), len(text2))
    
    def get_full_text(self, ocr_results: List[Dict]) -> str:
        """Extract full text from OCR results."""
        return ' '.join([result['text'] for result in ocr_results])
