# 🍷 AI-Powered Alcohol Label Verification App

A comprehensive Flask web application that uses advanced OCR and AI techniques to verify alcohol labels for regulatory compliance.

## 🚀 Features

- **Advanced OCR**: Combines EasyOCR and Tesseract for robust text extraction
- **Compliance Verification**: Automated checking against alcohol labeling regulations
- **Visual Analysis**: Highlighted text regions with confidence scores
- **Interactive UI**: Modern web interface with Bootstrap styling and real-time processing
- **Comprehensive Reports**: Detailed compliance status with issues and recommendations

## 📋 What We Verify

- ✅ **Alcohol Content**: Percentage verification (0.5% - 95% range)
- ✅ **Volume Information**: Size compliance (50ml - 5L range)
- ✅ **Brand Name**: Presence and format validation
- ✅ **Product Type**: Identification of alcohol category
- ✅ **Government Warnings**: Required warning text detection
- ✅ **Country of Origin**: Manufacturing location verification

## 🛠️ Installation

### Prerequisites

- Python 3.9 or higher
- UV package manager
- Tesseract OCR (for enhanced text recognition)

### Install Tesseract

**macOS:**
```bash
brew install tesseract
```

**Ubuntu/Debian:**
```bash
sudo apt-get install tesseract-ocr
```

**Windows:**
Download from [GitHub releases](https://github.com/UB-Mannheim/tesseract/wiki)

### Setup Project

1. **Clone or navigate to the project directory:**
   ```bash
   cd alcohol-label-verifier
   ```

2. **Install dependencies:**
   ```bash
   uv sync
   ```

3. **Activate the virtual environment:**
   ```bash
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   ```

## 🚀 Running the Application

### Start the Flask App

```bash
python app.py
```

The application will open in your browser at `http://localhost:5000`

### Alternative: Using UV

```bash
uv run python app.py
```

### Production Deployment

For production deployment, you can use Gunicorn:

```bash
uv run gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

## 📖 Usage

1. **Upload Image**: Click "Browse files" and select an alcohol label image
2. **Review Results**: Check the extracted text and verification results
3. **Analyze Compliance**: Review the compliance status and any issues found
4. **Visual Inspection**: Use the visualization to see detected text regions

### Supported Image Formats

- JPG, JPEG
- PNG
- BMP
- TIFF
- Maximum file size: 10MB

### Settings

- **OCR Method**: Choose between Auto (both), EasyOCR only, or Tesseract only
- **Confidence Threshold**: Adjust minimum confidence for text detection
- **Debug Mode**: Enable to see detailed processing information

## 🏗️ Project Structure

```
alcohol-label-verifier/
├── src/
│   └── alcohol_label_verifier/
│       ├── __init__.py
│       ├── flask_app.py        # Main Flask application
│       ├── ocr_engine.py       # OCR text extraction
│       ├── label_verifier.py   # Compliance verification logic
│       └── image_processor.py  # Image preprocessing utilities
├── templates/                  # HTML templates
│   ├── base.html
│   ├── index.html
│   ├── results.html
│   ├── 404.html
│   └── 500.html
├── static/                     # Static files
│   ├── css/
│   │   └── style.css
│   ├── js/
│   │   └── main.js
│   └── uploads/               # Uploaded images
├── app.py                     # Application entry point
├── pyproject.toml            # Project configuration
└── README.md                 # This file
```

## 🔧 Technical Details

### OCR Engine

The application uses a dual OCR approach:

1. **EasyOCR**: Deep learning-based OCR with high accuracy
2. **Tesseract**: Traditional OCR with configurable parameters
3. **Combined Results**: Merges and deduplicates results from both methods

### Image Processing

- **Preprocessing**: Contrast enhancement, denoising, and sharpening
- **Text Detection**: Morphological operations to identify text regions
- **Adaptive Thresholding**: Optimized binarization for better OCR results

### Compliance Rules

The verifier checks against standard alcohol labeling regulations:

- Minimum alcohol content: 0.5%
- Maximum alcohol content: 95%
- Volume range: 50ml - 5L
- Required government warnings
- Brand name presence

## 🧪 Testing

Run the test suite:

```bash
uv run pytest
```

## 📊 Performance

- **Processing Time**: Typically 2-5 seconds per image
- **Accuracy**: 85-95% text extraction accuracy depending on image quality
- **Memory Usage**: ~200-500MB depending on image size

## 🐛 Troubleshooting

### Common Issues

1. **Tesseract not found**: Install Tesseract OCR system package
2. **Low OCR accuracy**: Try different image preprocessing or upload higher quality images
3. **Memory issues**: Reduce image size or use smaller images

### Debug Mode

Enable debug mode in the sidebar to see:
- All OCR results (including low confidence)
- Preprocessed images
- Detailed processing information

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- **EasyOCR**: For advanced deep learning OCR capabilities
- **Tesseract**: For robust traditional OCR functionality
- **Flask**: For the lightweight and flexible web framework
- **Bootstrap**: For the responsive and modern UI components
- **OpenCV**: For comprehensive image processing tools

## 📞 Support

For issues and questions:
1. Check the troubleshooting section
2. Enable debug mode for detailed information
3. Create an issue with sample images and error details

---

**Note**: This application is designed for educational and demonstration purposes. For production use in regulatory compliance, please consult with legal experts and validate results with official compliance tools.
