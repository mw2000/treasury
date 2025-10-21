"""Alcohol label verification logic."""

import re
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class ComplianceStatus(Enum):
    """Compliance status enumeration."""
    COMPLIANT = "Compliant"
    NON_COMPLIANT = "Non-Compliant"
    WARNING = "Warning"
    UNKNOWN = "Unknown"


@dataclass
class VerificationResult:
    """Result of label verification."""
    status: ComplianceStatus
    issues: List[str]
    warnings: List[str]
    extracted_info: Dict[str, str]
    confidence_score: float
    field_comparisons: Dict[str, Dict[str, any]] = None  # New field for detailed comparisons


class AlcoholLabelVerifier:
    """Verifies alcohol labels for compliance with regulations."""
    
    def __init__(self):
        """Initialize the verifier with common patterns and rules."""
        self.required_elements = {
            'alcohol_content': r'(\d+(?:\.\d+)?)\s*%?\s*(?:alc|alcohol|abv|proof)',
            'volume': r'(\d+(?:\.\d+)?)\s*(ml|mL|L|liter|litre|fl\s*oz|ounce)',
            'brand_name': r'^[A-Za-z\s&\'-]+',
            'product_type': r'(vodka|whiskey|whisky|rum|gin|tequila|brandy|wine|beer|liqueur)',
            'country_origin': r'(made|produced|distilled|brewed)\s+in\s+([A-Za-z\s]+)',
            'government_warning': r'(government\s+warning|surgeon\s+general|pregnant|drinking|driving)',
        }
        
        self.compliance_rules = {
            'min_alcohol_content': 0.5,  # Minimum 0.5% ABV
            'max_alcohol_content': 95.0,  # Maximum 95% ABV
            'min_volume_ml': 50,  # Minimum 50ml
            'max_volume_ml': 5000,  # Maximum 5L
            'required_warning_present': True,
        }
    
    def verify_label(self, extracted_text: str, ocr_results: List[Dict], form_data: Dict[str, str] = None) -> VerificationResult:
        """
        Verify alcohol label compliance by comparing form data with label text.
        
        Args:
            extracted_text: Full text extracted from label via OCR
            ocr_results: Detailed OCR results with bounding boxes
            form_data: Dictionary containing expected values from the form
                - brand_name: Expected brand name
                - product_type: Expected product class/type
                - alcohol_content: Expected ABV percentage
                - net_contents: Expected volume (optional)
        
        Returns:
            VerificationResult with match/mismatch details
        """
        issues = []
        warnings = []
        extracted_info = {}
        field_comparisons = {}
        confidence_score = 0.0
        
        # Extract information from label text
        extracted_info = self._extract_label_information(extracted_text)
        
        if form_data:
            # NEW: Compare form data vs extracted label info
            verification_results = []
            
            logger.info(f"verify_label called with form_data: {form_data}")
            logger.info(f"extracted_info: {extracted_info}")
            
            # Check brand name match
            brand_result = self._compare_brand_name(
                form_data.get('brand_name', ''),
                extracted_info.get('brand_name', ''),
                extracted_text
            )
            verification_results.append(brand_result)
            field_comparisons['Brand Name'] = brand_result.get('comparison', {})
            
            # Check product type match
            type_result = self._compare_product_type(
                form_data.get('product_type', ''),
                extracted_info.get('product_type', ''),
                extracted_text
            )
            verification_results.append(type_result)
            field_comparisons['Product Type'] = type_result.get('comparison', {})
            
            # Check alcohol content match
            alc_result = self._compare_alcohol_content(
                form_data.get('alcohol_content', ''),
                extracted_info.get('alcohol_content', ''),
                extracted_text
            )
            verification_results.append(alc_result)
            field_comparisons['Alcohol Content'] = alc_result.get('comparison', {})
            
            # Check net contents if provided
            if form_data.get('net_contents'):
                vol_result = self._compare_net_contents(
                    form_data.get('net_contents', ''),
                    extracted_info.get('volume', ''),
                    extracted_text
                )
                verification_results.append(vol_result)
                field_comparisons['Net Contents'] = vol_result.get('comparison', {})
            
            # Check government warning (mandatory)
            warning_result = self._verify_government_warning(extracted_text)
            verification_results.append(warning_result)
            field_comparisons['Government Warning'] = warning_result.get('comparison', {})
            
            # Aggregate results
            for result in verification_results:
                issues.extend(result.get('issues', []))
                warnings.extend(result.get('warnings', []))
                confidence_score += result.get('confidence', 0)
            
            confidence_score = confidence_score / len(verification_results) if verification_results else 0
        else:
            # FALLBACK: Old behavior - just analyze label without form comparison
            verification_results = []
            
            alc_result = self._verify_alcohol_content(extracted_info.get('alcohol_content', ''))
            verification_results.append(alc_result)
            
            vol_result = self._verify_volume(extracted_info.get('volume', ''))
            verification_results.append(vol_result)
            
            brand_result = self._verify_brand_name(extracted_info.get('brand_name', ''))
            verification_results.append(brand_result)
            
            type_result = self._verify_product_type(extracted_info.get('product_type', ''))
            verification_results.append(type_result)
            
            warning_result = self._verify_government_warning(extracted_text)
            verification_results.append(warning_result)
            
            for result in verification_results:
                issues.extend(result.get('issues', []))
                warnings.extend(result.get('warnings', []))
                confidence_score += result.get('confidence', 0)
            
            confidence_score = confidence_score / len(verification_results) if verification_results else 0
        
        # Determine overall status
        status = self._determine_overall_status(issues, warnings)
        
        return VerificationResult(
            status=status,
            issues=issues,
            warnings=warnings,
            extracted_info=extracted_info,
            confidence_score=confidence_score,
            field_comparisons=field_comparisons if form_data else {}
        )
    
    def _extract_label_information(self, text: str) -> Dict[str, str]:
        """Extract structured information from label text."""
        extracted = {}
        
        for element, pattern in self.required_elements.items():
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                if element in ['alcohol_content', 'volume']:
                    extracted[element] = match.group(1)
                elif element == 'country_origin':
                    extracted[element] = match.group(2) if len(match.groups()) > 1 else match.group(0)
                else:
                    extracted[element] = match.group(0)
        
        return extracted
    
    def _verify_alcohol_content(self, content: str) -> Dict:
        """Verify alcohol content compliance."""
        result = {'issues': [], 'warnings': [], 'confidence': 0}
        
        if not content:
            result['issues'].append("Alcohol content not found on label")
            return result
        
        try:
            alc_percentage = float(content)
            result['confidence'] = 0.9
            
            if alc_percentage < self.compliance_rules['min_alcohol_content']:
                result['issues'].append(f"Alcohol content too low: {alc_percentage}%")
            elif alc_percentage > self.compliance_rules['max_alcohol_content']:
                result['issues'].append(f"Alcohol content too high: {alc_percentage}%")
            elif alc_percentage > 40:
                result['warnings'].append(f"High alcohol content: {alc_percentage}%")
            
        except ValueError:
            result['issues'].append(f"Invalid alcohol content format: {content}")
            result['confidence'] = 0.1
        
        return result
    
    def _verify_volume(self, volume: str) -> Dict:
        """Verify volume compliance."""
        result = {'issues': [], 'warnings': [], 'confidence': 0}
        
        if not volume:
            result['issues'].append("Volume not found on label")
            return result
        
        try:
            vol_value = float(volume)
            result['confidence'] = 0.8
            
            # Assume ml if no unit specified
            if vol_value < self.compliance_rules['min_volume_ml']:
                result['issues'].append(f"Volume too small: {vol_value}ml")
            elif vol_value > self.compliance_rules['max_volume_ml']:
                result['warnings'].append(f"Large volume: {vol_value}ml")
            
        except ValueError:
            result['issues'].append(f"Invalid volume format: {volume}")
            result['confidence'] = 0.1
        
        return result
    
    def _verify_brand_name(self, brand: str) -> Dict:
        """Verify brand name presence."""
        result = {'issues': [], 'warnings': [], 'confidence': 0}
        
        if not brand:
            result['issues'].append("Brand name not found on label")
            return result
        
        if len(brand.strip()) < 2:
            result['warnings'].append("Brand name appears to be too short")
            result['confidence'] = 0.3
        else:
            result['confidence'] = 0.9
        
        return result
    
    def _verify_product_type(self, product_type: str) -> Dict:
        """Verify product type identification."""
        result = {'issues': [], 'warnings': [], 'confidence': 0}
        
        if not product_type:
            result['warnings'].append("Product type not clearly identified")
            result['confidence'] = 0.2
        else:
            result['confidence'] = 0.8
        
        return result
    
    def _verify_government_warning(self, text: str) -> Dict:
        """Verify government warning presence."""
        result = {'issues': [], 'warnings': [], 'confidence': 0}
        
        # Normalize text for better matching (remove extra spaces, make lowercase)
        normalized_text = ' '.join(text.lower().split())
        
        warning_patterns = [
            r'government\s*warning',  # Allow 0 or more spaces
            r'surgeon\s*general',
            r'pregnan',  # Partial match for pregnancy/pregnant
            r'drinking\s*and\s*driving',
            r'health\s*(?:problems|risks)',
            r'birth\s*defects',
            r'impair',  # For "impairs your ability"
        ]
        
        warning_found = any(re.search(pattern, normalized_text, re.IGNORECASE) for pattern in warning_patterns)
        
        # Additional check: look for "warning" near "government"
        if not warning_found:
            # Check if both words exist within 20 characters of each other
            if 'government' in normalized_text and 'warning' in normalized_text:
                gov_pos = normalized_text.find('government')
                warn_pos = normalized_text.find('warning')
                if abs(gov_pos - warn_pos) < 20:
                    warning_found = True
        
        # Add comparison info for table display
        result['comparison'] = {
            'expected': 'GOVERNMENT WARNING (required)',
            'found': 'Present' if warning_found else 'Not found',
            'match': warning_found
        }
        
        if not warning_found and self.compliance_rules['required_warning_present']:
            result['issues'].append("Government warning not found on label")
            result['confidence'] = 0.1
        else:
            result['confidence'] = 0.9
        
        return result
    
    def _compare_brand_name(self, expected: str, extracted: str, full_text: str) -> Dict:
        """Compare expected brand name with label text."""
        result = {'issues': [], 'warnings': [], 'confidence': 0}
        
        logger.info(f"_compare_brand_name called with expected='{expected}', extracted='{extracted}'")
        
        if not expected or expected.strip() == '':
            result['warnings'].append("No brand name provided in form")
            result['comparison'] = {'expected': 'N/A', 'found': extracted or 'Not found', 'match': False}
            return result
        
        # Check if expected brand is in extracted text (case-insensitive)
        expected_lower = expected.lower().strip()
        full_text_lower = full_text.lower()
        
        # Direct match in full text
        if expected_lower in full_text_lower:
            result['confidence'] = 0.95
            result['comparison'] = {'expected': expected, 'found': expected, 'match': True}
        # Check extracted brand name
        elif extracted and self._fuzzy_match(expected, extracted):
            result['confidence'] = 0.8
            result['comparison'] = {'expected': expected, 'found': extracted, 'match': True}
        else:
            result['issues'].append(f"Brand name mismatch: Expected '{expected}', not clearly found on label")
            result['confidence'] = 0.2
            result['comparison'] = {'expected': expected, 'found': extracted or 'Not found', 'match': False}
        
        return result
    
    def _compare_product_type(self, expected: str, extracted: str, full_text: str) -> Dict:
        """Compare expected product type with label text."""
        result = {'issues': [], 'warnings': [], 'confidence': 0}
        
        if not expected:
            result['warnings'].append("No product type provided in form")
            result['comparison'] = {'expected': 'N/A', 'found': extracted or 'Not found', 'match': False}
            return result
        
        expected_lower = expected.lower().strip()
        full_text_lower = full_text.lower()
        
        # Check for exact or partial match
        if expected_lower in full_text_lower:
            result['confidence'] = 0.95
            result['comparison'] = {'expected': expected, 'found': expected, 'match': True}
        elif extracted and self._fuzzy_match(expected, extracted):
            result['confidence'] = 0.7
            result['comparison'] = {'expected': expected, 'found': extracted, 'match': True}
        else:
            result['issues'].append(f"Product type mismatch: Expected '{expected}', not found on label")
            result['confidence'] = 0.2
            result['comparison'] = {'expected': expected, 'found': extracted or 'Not found', 'match': False}
        
        return result
    
    def _compare_alcohol_content(self, expected: str, extracted: str, full_text: str) -> Dict:
        """Compare expected alcohol content with label text."""
        result = {'issues': [], 'warnings': [], 'confidence': 0}
        
        if not expected:
            result['warnings'].append("No alcohol content provided in form")
            result['comparison'] = {'expected': 'N/A', 'found': extracted or 'Not found', 'match': False}
            return result
        
        try:
            expected_value = float(expected)
            
            # Try to find the number in OCR extracted info or full text
            if extracted:
                extracted_value = float(extracted)
                # Allow 0.5% tolerance for OCR errors
                if abs(expected_value - extracted_value) <= 0.5:
                    result['confidence'] = 0.95
                    result['comparison'] = {
                        'expected': f"{expected_value}%",
                        'found': f"{extracted_value}%",
                        'match': True
                    }
                else:
                    result['issues'].append(f"Alcohol content mismatch: Expected {expected_value}%, found {extracted_value}%")
                    result['confidence'] = 0.3
                    result['comparison'] = {
                        'expected': f"{expected_value}%",
                        'found': f"{extracted_value}%",
                        'match': False
                    }
            else:
                # Try to find percentage in full text
                percentage_pattern = r'(\d+(?:\.\d+)?)\s*%'
                matches = re.findall(percentage_pattern, full_text)
                
                found_match = False
                for match in matches:
                    match_value = float(match)
                    if abs(expected_value - match_value) <= 0.5:
                        result['confidence'] = 0.85
                        result['comparison'] = {
                            'expected': f"{expected_value}%",
                            'found': f"{match_value}%",
                            'match': True
                        }
                        found_match = True
                        break
                
                if not found_match:
                    result['issues'].append(f"Alcohol content mismatch: Expected {expected_value}%, not found on label")
                    result['confidence'] = 0.1
                    result['comparison'] = {
                        'expected': f"{expected_value}%",
                        'found': 'Not found',
                        'match': False
                    }
        except ValueError:
            result['warnings'].append(f"Invalid alcohol content format: {expected}")
            result['confidence'] = 0.1
            result['comparison'] = {'expected': expected, 'found': 'Invalid format', 'match': False}
        
        return result
    
    def _compare_net_contents(self, expected: str, extracted: str, full_text: str) -> Dict:
        """Compare expected net contents with label text."""
        result = {'issues': [], 'warnings': [], 'confidence': 0}
        
        if not expected:
            result['comparison'] = {'expected': 'N/A', 'found': extracted or 'Not found', 'match': False}
            return result
        
        expected_lower = expected.lower().strip()
        full_text_lower = full_text.lower()
        
        # Extract numbers from expected and found values
        import re
        expected_numbers = re.findall(r'\d+(?:\.\d+)?', expected)
        
        # Check if exact volume string appears in text
        if expected_lower in full_text_lower:
            result['confidence'] = 0.9
            result['comparison'] = {'expected': expected, 'found': expected, 'match': True}
        elif extracted:
            # Extract numbers from what was found
            extracted_numbers = re.findall(r'\d+(?:\.\d+)?', extracted)
            
            # Compare the numeric values
            if expected_numbers and extracted_numbers:
                # Compare first number (the volume value)
                if expected_numbers[0] == extracted_numbers[0]:
                    result['confidence'] = 0.85
                    result['comparison'] = {'expected': expected, 'found': extracted, 'match': True}
                else:
                    result['issues'].append(f"Net contents mismatch: Expected '{expected}', found '{extracted}'")
                    result['confidence'] = 0.3
                    result['comparison'] = {'expected': expected, 'found': extracted, 'match': False}
            else:
                result['warnings'].append(f"Net contents unclear: Expected '{expected}', found '{extracted}'")
                result['confidence'] = 0.4
                result['comparison'] = {'expected': expected, 'found': extracted, 'match': False}
        else:
            result['warnings'].append(f"Net contents not found: Expected '{expected}'")
            result['confidence'] = 0.1
            result['comparison'] = {'expected': expected, 'found': 'Not found', 'match': False}
        
        return result
    
    def _fuzzy_match(self, str1: str, str2: str, threshold: float = 0.8) -> bool:
        """Check if two strings are similar enough (fuzzy matching)."""
        if not str1 or not str2:
            return False
        
        str1_lower = str1.lower().strip()
        str2_lower = str2.lower().strip()
        
        # Exact match
        if str1_lower == str2_lower:
            return True
        
        # One contains the other
        if str1_lower in str2_lower or str2_lower in str1_lower:
            return True
        
        # Simple character-based similarity
        common_chars = sum(1 for c in str1_lower if c in str2_lower)
        similarity = common_chars / max(len(str1_lower), len(str2_lower))
        
        return similarity >= threshold
    
    def _verify_country_origin(self, origin: str) -> Dict:
        """Verify country of origin information."""
        result = {'issues': [], 'warnings': [], 'confidence': 0}
        
        if not origin:
            result['warnings'].append("Country of origin not clearly stated")
            result['confidence'] = 0.3
        else:
            result['confidence'] = 0.7
        
        return result
    
    def _determine_overall_status(self, issues: List[str], warnings: List[str]) -> ComplianceStatus:
        """Determine overall compliance status."""
        if issues:
            return ComplianceStatus.NON_COMPLIANT
        elif warnings:
            return ComplianceStatus.WARNING
        else:
            return ComplianceStatus.COMPLIANT
