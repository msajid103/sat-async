# app/services/ocr_service.py
import os
import re
from typing import Dict, Optional, List, Tuple
from google.cloud import vision
from google.cloud.vision_v1 import types
import logging
from datetime import datetime

from app.core.config import settings

logger = logging.getLogger(__name__)

class OCRService:
    def __init__(self):
        """Initialize Google Cloud Vision client"""
        os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = settings.GOOGLE_APPLICATION_CREDENTIALS
        self.client = vision.ImageAnnotatorClient()
    
    def process_image(self, image_path: str) -> Dict:
        """
        Process an image file using Google Cloud Vision OCR
        
        Args:
            image_path: Path to the image file
            
        Returns:
            Dictionary containing OCR results and extracted data
        """
        try:
            with open(image_path, 'rb') as image_file:
                content = image_file.read()
            
            image = types.Image(content=content)
            response = self.client.text_detection(image=image)
            
            if response.error.message:
                raise Exception(f"OCR Error: {response.error.message}")
            
            texts = response.text_annotations
            if not texts:
                return {
                    "raw_text": "",
                    "confidence": 0.0,
                    "extracted_data": {}
                }
            
            # First annotation contains the entire text
            full_text = texts[0].description
            
            # Extract structured data
            extracted_data = self.parse_receipt_data(full_text)
            
            return {
                "raw_text": full_text,
                "confidence": self._calculate_confidence(texts),
                "extracted_data": extracted_data
            }
            
        except Exception as e:
            logger.error(f"OCR processing failed: {str(e)}")
            raise
    
    def process_pdf(self, pdf_path: str) -> Dict:
        """
        Process a PDF file using Google Cloud Vision OCR
        
        Args:
            pdf_path: Path to the PDF file
            
        Returns:
            Dictionary containing OCR results and extracted data
        """
        try:
            with open(pdf_path, 'rb') as pdf_file:
                content = pdf_file.read()
            
            pdf = types.Document(content=content, mime_type='application/pdf')
            response = self.client.document_text_detection(document=pdf)
            
            if response.error.message:
                raise Exception(f"OCR Error: {response.error.message}")
            
            full_text = response.full_text_annotation.text if response.full_text_annotation else ""
            
            # Extract structured data
            extracted_data = self.parse_receipt_data(full_text)
            
            return {
                "raw_text": full_text,
                "confidence": 0.9,  # PDF OCR typically has high confidence
                "extracted_data": extracted_data
            }
            
        except Exception as e:
            logger.error(f"PDF OCR processing failed: {str(e)}")
            raise
    
    def parse_receipt_data(self, text: str) -> Dict:
        """
        Parse receipt data from OCR text
        
        Args:
            text: Raw OCR text
            
        Returns:
            Dictionary with extracted receipt fields
        """
        data = {
            "rfc": self._extract_rfc(text),
            "cfdi": self._extract_cfdi(text),
            "business_name": self._extract_business_name(text),
            "total_amount": self._extract_total(text),
            "subtotal": self._extract_subtotal(text),
            "tax_amount": self._extract_tax(text),
            "receipt_date": self._extract_date(text),
            "receipt_number": self._extract_receipt_number(text),
            "payment_method": self._extract_payment_method(text),
            "line_items": self._extract_line_items(text)
        }
        
        return {k: v for k, v in data.items() if v is not None}
    
    def _extract_rfc(self, text: str) -> Optional[str]:
        """Extract RFC (Mexican Tax ID) from text"""
        # RFC format: 4 letters + 6 digits + 3 alphanumeric (or 3 letters + 6 digits + 3 alphanumeric)
        patterns = [
            r'RFC[\s:]*([A-ZÑ&]{3,4}\d{6}[A-Z0-9]{3})',
            r'R\.F\.C\.[\s:]*([A-ZÑ&]{3,4}\d{6}[A-Z0-9]{3})',
            r'\b([A-ZÑ&]{3,4}\d{6}[A-Z0-9]{3})\b'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text.upper())
            if match:
                rfc = match.group(1)
                if self._validate_rfc_format(rfc):
                    return rfc
        return None
    
    def _extract_cfdi(self, text: str) -> Optional[str]:
        """Extract CFDI (UUID) from text"""
        # CFDI is a UUID format
        patterns = [
            r'UUID[\s:]*([A-F0-9]{8}-[A-F0-9]{4}-[A-F0-9]{4}-[A-F0-9]{4}-[A-F0-9]{12})',
            r'CFDI[\s:]*([A-F0-9]{8}-[A-F0-9]{4}-[A-F0-9]{4}-[A-F0-9]{4}-[A-F0-9]{12})',
            r'\b([A-F0-9]{8}-[A-F0-9]{4}-[A-F0-9]{4}-[A-F0-9]{4}-[A-F0-9]{12})\b'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text.upper())
            if match:
                return match.group(1)
        return None
    
    def _extract_business_name(self, text: str) -> Optional[str]:
        """Extract business name from text"""
        lines = text.split('\n')
        # Usually business name is in the first few lines
        if lines:
            for line in lines[:5]:
                line = line.strip()
                if len(line) > 5 and not re.match(r'^\d+$', line):
                    return line
        return None
    
    def _extract_total(self, text: str) -> Optional[float]:
        """Extract total amount from text"""
        patterns = [
            r'TOTAL[\s:]*\$?\s*([0-9,]+\.?\d{0,2})',
            r'Total[\s:]*\$?\s*([0-9,]+\.?\d{0,2})',
            r'IMPORTE TOTAL[\s:]*\$?\s*([0-9,]+\.?\d{0,2})'
        ]
        
        return self._extract_amount(text, patterns)
    
    def _extract_subtotal(self, text: str) -> Optional[float]:
        """Extract subtotal amount from text"""
        patterns = [
            r'SUBTOTAL[\s:]*\$?\s*([0-9,]+\.?\d{0,2})',
            r'Subtotal[\s:]*\$?\s*([0-9,]+\.?\d{0,2})',
            r'Sub-Total[\s:]*\$?\s*([0-9,]+\.?\d{0,2})'
        ]
        
        return self._extract_amount(text, patterns)
    
    def _extract_tax(self, text: str) -> Optional[float]:
        """Extract tax amount from text"""
        patterns = [
            r'IVA[\s:]*\$?\s*([0-9,]+\.?\d{0,2})',
            r'I\.V\.A\.[\s:]*\$?\s*([0-9,]+\.?\d{0,2})',
            r'IMPUESTO[\s:]*\$?\s*([0-9,]+\.?\d{0,2})',
            r'TAX[\s:]*\$?\s*([0-9,]+\.?\d{0,2})'
        ]
        
        return self._extract_amount(text, patterns)
    
    def _extract_amount(self, text: str, patterns: List[str]) -> Optional[float]:
        """Helper to extract monetary amounts"""
        for pattern in patterns:
            match = re.search(pattern, text.upper())
            if match:
                amount_str = match.group(1).replace(',', '')
                try:
                    return float(amount_str)
                except ValueError:
                    continue
        return None
    
    def _extract_date(self, text: str) -> Optional[datetime]:
        """Extract receipt date from text"""
        # Common date patterns in Mexico
        patterns = [
            r'(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
            r'(\d{1,2}\s+(?:ENE|FEB|MAR|ABR|MAY|JUN|JUL|AGO|SEP|OCT|NOV|DIC)[A-Z]*\s+\d{2,4})',
            r'FECHA[\s:]*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text.upper())
            if match:
                date_str = match.group(1)
                try:
                    # Try different date formats
                    for fmt in ['%d/%m/%Y', '%d-%m-%Y', '%d/%m/%y', '%d-%m-%y']:
                        try:
                            return datetime.strptime(date_str, fmt)
                        except ValueError:
                            continue
                except Exception:
                    continue
        return None
    
    def _extract_receipt_number(self, text: str) -> Optional[str]:
        """Extract receipt/folio number from text"""
        patterns = [
            r'FOLIO[\s:]*([A-Z0-9-]+)',
            r'TICKET[\s:]*([A-Z0-9-]+)',
            r'NO\.[\s:]*([A-Z0-9-]+)',
            r'RECIBO[\s:]*([A-Z0-9-]+)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text.upper())
            if match:
                return match.group(1)
        return None
    
    def _extract_payment_method(self, text: str) -> Optional[str]:
        """Extract payment method from text"""
        payment_methods = {
            'EFECTIVO': 'Cash',
            'TARJETA': 'Card',
            'DEBITO': 'Debit',
            'CREDITO': 'Credit',
            'TRANSFERENCIA': 'Transfer'
        }
        
        text_upper = text.upper()
        for key, value in payment_methods.items():
            if key in text_upper:
                return value
        return None
    
    def _extract_line_items(self, text: str) -> List[Dict]:
        """Extract line items from receipt text"""
        # This is a simplified extraction
        # In production, you'd need more sophisticated parsing
        line_items = []
        lines = text.split('\n')
        
        for line in lines:
            # Look for lines with quantity, description, and price pattern
            # Pattern: quantity description price
            match = re.search(r'(\d+\.?\d*)\s+(.+?)\s+\$?\s*([0-9,]+\.?\d{0,2})', line.strip())
            if match:
                try:
                    quantity = float(match.group(1))
                    description = match.group(2).strip()
                    price = float(match.group(3).replace(',', ''))
                    
                    line_items.append({
                        'quantity': quantity,
                        'description': description,
                        'unit_price': price / quantity if quantity > 0 else price,
                        'total_price': price
                    })
                except ValueError:
                    continue
        
        return line_items
    
    def _validate_rfc_format(self, rfc: str) -> bool:
        """Validate RFC format"""
        if not rfc:
            return False
        
        # Physical person: 4 letters + 6 digits + 3 alphanumeric
        # Moral person: 3 letters + 6 digits + 3 alphanumeric
        pattern = r'^[A-ZÑ&]{3,4}\d{6}[A-Z0-9]{3}'
        return bool(re.match(pattern, rfc.upper()))
    
    def _calculate_confidence(self, texts) -> float:
        """Calculate average confidence score from OCR results"""
        if len(texts) <= 1:
            return 0.0
        
        confidences = []
        for text in texts[1:]:  # Skip first annotation (full text)
            if hasattr(text, 'confidence'):
                confidences.append(text.confidence)
        
        return sum(confidences) / len(confidences) if confidences else 0.0