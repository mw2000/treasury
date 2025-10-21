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
    
    def verify_label(self, extracted_text: str, ocr_results: List[Dict]) -> VerificationResult:
        """Verify alcohol label compliance."""
        issues = []
        warnings = []
        extracted_info = {}
        confidence_score = 0.0
        
        # Extract information from text
        extracted_info = self._extract_label_information(extracted_text)
        
        # Verify each required element
        verification_results = []
        
        # Check alcohol content
        alc_result = self._verify_alcohol_content(extracted_info.get('alcohol_content', ''))
        verification_results.append(alc_result)
        
        # Check volume
        vol_result = self._verify_volume(extracted_info.get('volume', ''))
        verification_results.append(vol_result)
        
        # Check brand name
        brand_result = self._verify_brand_name(extracted_info.get('brand_name', ''))
        verification_results.append(brand_result)
        
        # Check product type
        type_result = self._verify_product_type(extracted_info.get('product_type', ''))
        verification_results.append(type_result)
        
        # Check government warning
        warning_result = self._verify_government_warning(extracted_text)
        verification_results.append(warning_result)
        
        # Check country of origin
        origin_result = self._verify_country_origin(extracted_info.get('country_origin', ''))
        verification_results.append(origin_result)
        
        # Aggregate results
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
            confidence_score=confidence_score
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
        
        warning_patterns = [
            r'government\s+warning',
            r'surgeon\s+general',
            r'pregnant',
            r'drinking\s+and\s+driving',
            r'health\s+risks'
        ]
        
        warning_found = any(re.search(pattern, text, re.IGNORECASE) for pattern in warning_patterns)
        
        if not warning_found and self.compliance_rules['required_warning_present']:
            result['issues'].append("Government warning not found on label")
            result['confidence'] = 0.1
        else:
            result['confidence'] = 0.9
        
        return result
    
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
