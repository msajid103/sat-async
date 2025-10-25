# app/services/validation_service.py
import re
from typing import Dict, List
from app.models.models import Receipt

class ValidationService:
    """Service for validating receipt data and Mexican tax identifiers"""
    
    def validate_rfc_format(self, rfc: str) -> bool:
        """
        Validate RFC (Mexican Tax ID) format
        
        Physical person: 4 letters + 6 digits + 3 alphanumeric
        Moral person: 3 letters + 6 digits + 3 alphanumeric
        """
        if not rfc:
            return False
        
        rfc = rfc.upper().strip()
        pattern = r'^[A-ZÑ&]{3,4}\d{6}[A-Z0-9]{3}$'
        
        if not re.match(pattern, rfc):
            return False
        
        # Additional validation: check length
        if len(rfc) not in [12, 13]:
            return False
        
        return True
    
    def validate_cfdi_format(self, cfdi: str) -> bool:
        """
        Validate CFDI (UUID) format
        
        CFDI uses UUID format: 8-4-4-4-12 hexadecimal characters
        """
        if not cfdi:
            return False
        
        cfdi = cfdi.upper().strip()
        uuid_pattern = r'^[A-F0-9]{8}-[A-F0-9]{4}-[A-F0-9]{4}-[A-F0-9]{4}-[A-F0-9]{12}$'
        
        return bool(re.match(uuid_pattern, cfdi))
    
    def validate_receipt_data(self, receipt: Receipt) -> Dict:
        """
        Validate receipt data for completeness and correctness
        
        Returns a dictionary of validation errors
        """
        errors = {}
        
        # Validate RFC if present
        if receipt.rfc and not self.validate_rfc_format(receipt.rfc):
            errors['rfc'] = 'Invalid RFC format'
        
        # Validate CFDI if present
        if receipt.cfdi and not self.validate_cfdi_format(receipt.cfdi):
            errors['cfdi'] = 'Invalid CFDI format'
        
        # Validate amounts
        if receipt.total_amount is not None:
            if receipt.total_amount < 0:
                errors['total_amount'] = 'Total amount cannot be negative'
            
            # Check if total matches subtotal + tax
            if receipt.subtotal is not None and receipt.tax_amount is not None:
                calculated_total = receipt.subtotal + receipt.tax_amount
                # Allow small floating point differences
                if abs(calculated_total - receipt.total_amount) > 0.02:
                    errors['amount_mismatch'] = f'Total ({receipt.total_amount}) does not match subtotal + tax ({calculated_total})'
        
        if receipt.subtotal is not None and receipt.subtotal < 0:
            errors['subtotal'] = 'Subtotal cannot be negative'
        
        if receipt.tax_amount is not None and receipt.tax_amount < 0:
            errors['tax_amount'] = 'Tax amount cannot be negative'
        
        # Validate date
        if receipt.receipt_date:
            from datetime import datetime
            if receipt.receipt_date > datetime.now():
                errors['receipt_date'] = 'Receipt date cannot be in the future'
        
        return errors
    
    def validate_sat_api(self, rfc: str = None, cfdi: str = None) -> Dict:
        """
        Validate RFC/CFDI against SAT Mexico API
        
        TODO: Implement actual SAT API integration
        This is a placeholder for future implementation
        """
        result = {
            'success': False,
            'message': 'SAT API validation not implemented yet',
            'data': {}
        }
        
        # Placeholder for SAT API call
        # In production, this would make an actual API call to SAT
        
        return result