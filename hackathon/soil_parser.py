"""
Soil Report Parser Module
Extracts and cleans NPK data from soil analysis reports (PDF or text)
"""
import re
import os

try:
    import PyPDF2
    import pdfplumber
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False

def extract_text_from_pdf(pdf_path):
    """
    Extract text from PDF using pdfplumber (primary) and PyPDF2 (fallback)
    Returns: extracted text string
    """
    if not PDF_AVAILABLE:
        raise ImportError("PDF libraries not available. Install PyPDF2 and pdfplumber.")
    
    full_text = ""
    
    # Try pdfplumber first (better for tables)
    try:
        with pdfplumber.open(pdf_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text() or ""
                full_text += page_text + " "
                
                # Also extract tables
                tables = page.extract_tables()
                for table in tables:
                    if table:
                        for row in table:
                            if row:
                                row_text = " ".join([str(cell) if cell else "" for cell in row])
                                full_text += row_text + " "
    except Exception as e:
        print(f"pdfplumber extraction failed: {e}")
        # Fallback to PyPDF2
        try:
            with open(pdf_path, 'rb') as f:
                pdf_reader = PyPDF2.PdfReader(f)
                for page in pdf_reader.pages:
                    full_text += page.extract_text() or ""
        except Exception as e2:
            print(f"PyPDF2 extraction also failed: {e2}")
            raise Exception("Could not extract text from PDF")
    
    return full_text

def parse_npk_from_text(text):
    """
    Extract NPK values from text using multiple pattern matching strategies
    Returns: dict with 'nitrogen', 'phosphorus', 'potassium' (values or None)
    """
    text_lower = text.lower()
    npk_data = {
        'nitrogen': None,
        'phosphorus': None,
        'potassium': None
    }
    
    # Nitrogen patterns
    n_patterns = [
        r'nitrogen[:\s]*(\d+\.?\d*)',
        r'\bN[:\s]*[=:\s]*(\d+\.?\d*)',
        r'\bN\s*:\s*(\d+\.?\d*)',
        r'nitrogen\s*\(?N\)?[:\s]*(\d+\.?\d*)',
        r'\bN\s+(\d+\.?\d*)',
        r'nitrogen\s+content[:\s]*(\d+\.?\d*)'
    ]
    
    for pattern in n_patterns:
        matches = re.finditer(pattern, text_lower, re.IGNORECASE)
        for match in matches:
            try:
                value = float(match.group(1))
                # Validate range (typically 0-200 kg/ha)
                if 0 <= value <= 200:
                    npk_data['nitrogen'] = value
                    break
            except (ValueError, IndexError):
                continue
        if npk_data['nitrogen'] is not None:
            break
    
    # Phosphorus patterns
    p_patterns = [
        r'phosphorus[:\s]*(\d+\.?\d*)',
        r'\bP[:\s]*[=:\s]*(\d+\.?\d*)',
        r'\bP\s*:\s*(\d+\.?\d*)',
        r'phosphorus\s*\(?P\)?[:\s]*(\d+\.?\d*)',
        r'p2o5[:\s]*(\d+\.?\d*)',
        r'\bP\s+(\d+\.?\d*)',
        r'phosphorus\s+content[:\s]*(\d+\.?\d*)'
    ]
    
    for pattern in p_patterns:
        matches = re.finditer(pattern, text_lower, re.IGNORECASE)
        for match in matches:
            try:
                value = float(match.group(1))
                # Validate range (typically 0-150 kg/ha)
                if 0 <= value <= 150:
                    npk_data['phosphorus'] = value
                    break
            except (ValueError, IndexError):
                continue
        if npk_data['phosphorus'] is not None:
            break
    
    # Potassium patterns
    k_patterns = [
        r'potassium[:\s]*(\d+\.?\d*)',
        r'\bK[:\s]*[=:\s]*(\d+\.?\d*)',
        r'\bK\s*:\s*(\d+\.?\d*)',
        r'potassium\s*\(?K\)?[:\s]*(\d+\.?\d*)',
        r'k2o[:\s]*(\d+\.?\d*)',
        r'\bK\s+(\d+\.?\d*)',
        r'potassium\s+content[:\s]*(\d+\.?\d*)'
    ]
    
    for pattern in k_patterns:
        matches = re.finditer(pattern, text_lower, re.IGNORECASE)
        for match in matches:
            try:
                value = float(match.group(1))
                # Validate range (typically 0-200 kg/ha)
                if 0 <= value <= 200:
                    npk_data['potassium'] = value
                    break
            except (ValueError, IndexError):
                continue
        if npk_data['potassium'] is not None:
            break
    
    return npk_data

def extract_crop_from_text(text):
    """
    Extract crop name from text
    Returns: crop name (string) or None
    """
    text_lower = text.lower()
    common_crops = [
        'rice', 'wheat', 'maize', 'corn', 'cotton', 'sugarcane', 
        'barley', 'potato', 'tomato', 'chili', 'brinjal', 'onion',
        'groundnut', 'soybean', 'mustard', 'sunflower', 'pulses'
    ]
    
    for crop in common_crops:
        if crop in text_lower:
            # Capitalize first letter
            return crop.capitalize()
    
    # Try pattern matching
    crop_patterns = [
        r'crop[:\s]*([a-z]+)',
        r'crop\s+name[:\s]*([a-z]+)',
        r'crop\s+type[:\s]*([a-z]+)'
    ]
    
    for pattern in crop_patterns:
        match = re.search(pattern, text_lower)
        if match:
            crop_candidate = match.group(1).strip()
            if len(crop_candidate) > 2:
                return crop_candidate.capitalize()
    
    return None

def parse_soil_report(file_path, file_type='pdf'):
    """
    Main function to parse soil report
    Args:
        file_path: Path to the soil report file
        file_type: 'pdf' or 'text'
    Returns:
        dict with 'nitrogen', 'phosphorus', 'potassium', 'crop', 'raw_text'
    """
    if file_type.lower() == 'pdf':
        if not PDF_AVAILABLE:
            raise ImportError("PDF libraries not available")
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"PDF file not found: {file_path}")
        
        raw_text = extract_text_from_pdf(file_path)
    else:
        # Text file
        with open(file_path, 'r', encoding='utf-8') as f:
            raw_text = f.read()
    
    # Extract NPK values
    npk_data = parse_npk_from_text(raw_text)
    
    # Extract crop name
    crop = extract_crop_from_text(raw_text)
    
    return {
        'nitrogen': npk_data['nitrogen'],
        'phosphorus': npk_data['phosphorus'],
        'potassium': npk_data['potassium'],
        'crop': crop,
        'raw_text': raw_text[:1000]  # First 1000 chars for debugging
    }

