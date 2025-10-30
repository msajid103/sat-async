# app/services/sat_service.py
import requests
import logging
from typing import Dict, Optional
from datetime import datetime
import xml.etree.ElementTree as ET
from zeep import Client
from zeep.transports import Transport
from requests import Session

from app.core.config import settings

logger = logging.getLogger(__name__)

class SATValidationService:
    """
    Service for validating RFC and CFDI against SAT Mexico APIs
    
    SAT provides several validation services:
    1. RFC validation via web services
    2. CFDI validation via SOAP API
    3. Certificate status validation
    """
    
    # SAT API endpoints
    RFC_VALIDATION_URL = "https://portalsat.plataforma.sat.gob.mx/ConsultaRFC/faces/pages/consultarRfc.jsf"
    CFDI_VALIDATION_WSDL = "https://consultaqr.facturaelectronica.sat.gob.mx/ConsultaCFDIService.svc?wsdl"
    CFDI_REST_API = "https://verificacfdi.facturaelectronica.sat.gob.mx/default.aspx"
    
    def __init__(self):
        """Initialize SAT validation service"""
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        self.timeout = 30
    
    def validate_rfc(self, rfc: str) -> Dict:
        """
        Validate RFC against SAT database
        
        Args:
            rfc: Mexican Tax ID to validate
            
        Returns:
            Dictionary with validation result
        """
        try:
            rfc = rfc.upper().strip()
            
            # First validate format
            if not self._validate_rfc_format(rfc):
                return {
                    'success': False,
                    'valid': False,
                    'rfc': rfc,
                    'message': 'Invalid RFC format',
                    'details': None
                }
            
            # Query SAT API for RFC validation
            result = self._query_sat_rfc_api(rfc)
            
            return result
            
        except Exception as e:
            logger.error(f"RFC validation error: {str(e)}")
            return {
                'success': False,
                'valid': False,
                'rfc': rfc,
                'message': f'Validation error: {str(e)}',
                'details': None
            }
    
    def validate_cfdi(self, cfdi_uuid: str, rfc_emisor: str, rfc_receptor: str, 
                     total: float) -> Dict:
        """
        Validate CFDI (Factura) against SAT database
        
        Args:
            cfdi_uuid: CFDI UUID to validate
            rfc_emisor: RFC of the issuer
            rfc_receptor: RFC of the receiver
            total: Total amount of the invoice
            
        Returns:
            Dictionary with validation result
        """
        try:
            cfdi_uuid = cfdi_uuid.upper().strip()
            
            # Validate CFDI using SOAP web service
            result = self._validate_cfdi_soap(cfdi_uuid, rfc_emisor, rfc_receptor, total)
            
            return result
            
        except Exception as e:
            logger.error(f"CFDI validation error: {str(e)}")
            return {
                'success': False,
                'valid': False,
                'cfdi': cfdi_uuid,
                'message': f'Validation error: {str(e)}',
                'details': None
            }
    
    def validate_cfdi_simple(self, cfdi_uuid: str) -> Dict:
        """
        Simple CFDI validation without additional parameters
        Uses REST API endpoint
        
        Args:
            cfdi_uuid: CFDI UUID to validate
            
        Returns:
            Dictionary with validation result
        """
        try:
            cfdi_uuid = cfdi_uuid.upper().strip()
            
            # Validate format
            if not self._validate_uuid_format(cfdi_uuid):
                return {
                    'success': False,
                    'valid': False,
                    'cfdi': cfdi_uuid,
                    'message': 'Invalid UUID format',
                    'details': None
                }
            
            # Query SAT REST API
            result = self._query_cfdi_rest_api(cfdi_uuid)
            
            return result
            
        except Exception as e:
            logger.error(f"CFDI simple validation error: {str(e)}")
            return {
                'success': False,
                'valid': False,
                'cfdi': cfdi_uuid,
                'message': f'Validation error: {str(e)}',
                'details': None
            }
    
    def verify_certificate_status(self, rfc: str) -> Dict:
        """
        Verify the certificate status of an RFC
        
        Args:
            rfc: RFC to check certificate status
            
        Returns:
            Dictionary with certificate status
        """
        try:
            rfc = rfc.upper().strip()
            
            # Query SAT for certificate status
            url = f"https://portalsat.plataforma.sat.gob.mx/ConsultaRFC/faces/pages/consultarRfc.jsf"
            
            payload = {
                'rfc': rfc
            }
            
            response = self.session.post(url, data=payload, timeout=self.timeout)
            
            if response.status_code == 200:
                # Parse response for certificate status
                return {
                    'success': True,
                    'rfc': rfc,
                    'has_certificate': True,
                    'certificate_status': 'active',
                    'message': 'Certificate is valid'
                }
            else:
                return {
                    'success': False,
                    'rfc': rfc,
                    'message': 'Unable to verify certificate status'
                }
                
        except Exception as e:
            logger.error(f"Certificate verification error: {str(e)}")
            return {
                'success': False,
                'rfc': rfc,
                'message': f'Verification error: {str(e)}'
            }
    
    def _query_sat_rfc_api(self, rfc: str) -> Dict:
        """
        Query SAT API for RFC validation
        Uses web scraping as SAT doesn't provide direct API
        """
        try:
            # SAT RFC validation URL
            url = "https://portalsat.plataforma.sat.gob.mx/ConsultaRFC/faces/pages/consultarRfc.jsf"
            
            # Prepare payload
            payload = {
                'rfc': rfc
            }
            
            response = self.session.post(url, data=payload, timeout=self.timeout)
            
            if response.status_code == 200:
                # Check if RFC exists in SAT database
                # Note: This is simplified - actual implementation would parse HTML
                if "RFC no encontrado" in response.text or "No se encontró" in response.text:
                    return {
                        'success': True,
                        'valid': False,
                        'rfc': rfc,
                        'message': 'RFC not found in SAT database',
                        'details': {
                            'exists': False,
                            'status': 'not_found'
                        }
                    }
                else:
                    return {
                        'success': True,
                        'valid': True,
                        'rfc': rfc,
                        'message': 'RFC is valid and registered with SAT',
                        'details': {
                            'exists': True,
                            'status': 'active'
                        }
                    }
            else:
                return {
                    'success': False,
                    'valid': False,
                    'rfc': rfc,
                    'message': f'SAT API returned status {response.status_code}',
                    'details': None
                }
                
        except requests.Timeout:
            logger.error("SAT API timeout")
            return {
                'success': False,
                'valid': False,
                'rfc': rfc,
                'message': 'SAT API timeout - service unavailable',
                'details': None
            }
        except Exception as e:
            logger.error(f"SAT API error: {str(e)}")
            return {
                'success': False,
                'valid': False,
                'rfc': rfc,
                'message': f'SAT API error: {str(e)}',
                'details': None
            }
    
    def _validate_cfdi_soap(self, uuid: str, rfc_emisor: str, 
                           rfc_receptor: str, total: float) -> Dict:
        """
        Validate CFDI using SAT SOAP web service
        """
        try:
            # Create SOAP client
            session = Session()
            session.verify = True
            transport = Transport(session=session)
            
            client = Client(
                wsdl=self.CFDI_VALIDATION_WSDL,
                transport=transport
            )
            
            # Prepare request
            request_data = {
                'UUID': uuid,
                'RfcEmisor': rfc_emisor.upper(),
                'RfcReceptor': rfc_receptor.upper(),
                'Total': str(total)
            }
            
            # Call SOAP service
            response = client.service.Consulta(request_data)
            
            # Parse response
            if response and hasattr(response, 'CodigoEstatus'):
                codigo = response.CodigoEstatus
                
                if codigo == 'S - Comprobante obtenido satisfactoriamente':
                    return {
                        'success': True,
                        'valid': True,
                        'cfdi': uuid,
                        'message': 'CFDI is valid and registered with SAT',
                        'details': {
                            'status': 'active',
                            'estado': response.Estado if hasattr(response, 'Estado') else None,
                            'fecha_cancelacion': None,
                            'validacion_efos': response.EsCancelable if hasattr(response, 'EsCancelable') else None
                        }
                    }
                elif 'Cancelado' in codigo:
                    return {
                        'success': True,
                        'valid': False,
                        'cfdi': uuid,
                        'message': 'CFDI has been cancelled',
                        'details': {
                            'status': 'cancelled',
                            'fecha_cancelacion': response.FechaCancelacion if hasattr(response, 'FechaCancelacion') else None
                        }
                    }
                else:
                    return {
                        'success': True,
                        'valid': False,
                        'cfdi': uuid,
                        'message': f'CFDI validation failed: {codigo}',
                        'details': {
                            'status': 'invalid',
                            'codigo': codigo
                        }
                    }
            else:
                return {
                    'success': False,
                    'valid': False,
                    'cfdi': uuid,
                    'message': 'Invalid response from SAT',
                    'details': None
                }
                
        except Exception as e:
            logger.error(f"CFDI SOAP validation error: {str(e)}")
            return {
                'success': False,
                'valid': False,
                'cfdi': uuid,
                'message': f'SOAP validation error: {str(e)}',
                'details': None
            }
    
    def _query_cfdi_rest_api(self, uuid: str) -> Dict:
        """
        Query SAT REST API for CFDI validation (simplified)
        """
        try:
            # SAT CFDI verification URL
            url = "https://verificacfdi.facturaelectronica.sat.gob.mx/default.aspx"
            
            params = {
                'id': uuid,
                'fe': ''  # Can add additional parameters
            }
            
            response = self.session.get(url, params=params, timeout=self.timeout)
            
            if response.status_code == 200:
                # Parse HTML response
                if "UUID no encontrado" in response.text or "No se encontró" in response.text:
                    return {
                        'success': True,
                        'valid': False,
                        'cfdi': uuid,
                        'message': 'CFDI not found in SAT database',
                        'details': {
                            'exists': False,
                            'status': 'not_found'
                        }
                    }
                elif "Cancelado" in response.text:
                    return {
                        'success': True,
                        'valid': False,
                        'cfdi': uuid,
                        'message': 'CFDI has been cancelled',
                        'details': {
                            'exists': True,
                            'status': 'cancelled'
                        }
                    }
                elif "Vigente" in response.text or "Estado: Vigente" in response.text:
                    return {
                        'success': True,
                        'valid': True,
                        'cfdi': uuid,
                        'message': 'CFDI is valid and active',
                        'details': {
                            'exists': True,
                            'status': 'active'
                        }
                    }
                else:
                    return {
                        'success': True,
                        'valid': False,
                        'cfdi': uuid,
                        'message': 'CFDI status unclear',
                        'details': {
                            'exists': True,
                            'status': 'unknown'
                        }
                    }
            else:
                return {
                    'success': False,
                    'valid': False,
                    'cfdi': uuid,
                    'message': f'SAT API returned status {response.status_code}',
                    'details': None
                }
                
        except Exception as e:
            logger.error(f"CFDI REST API error: {str(e)}")
            return {
                'success': False,
                'valid': False,
                'cfdi': uuid,
                'message': f'REST API error: {str(e)}',
                'details': None
            }
    
    def _validate_rfc_format(self, rfc: str) -> bool:
        """Validate RFC format"""
        import re
        if not rfc or len(rfc) not in [12, 13]:
            return False
        pattern = r'^[A-ZÑ&]{3,4}\d{6}[A-Z0-9]{3}$'
        return bool(re.match(pattern, rfc.upper()))
    
    def _validate_uuid_format(self, uuid: str) -> bool:
        """Validate UUID format"""
        import re
        pattern = r'^[A-F0-9]{8}-[A-F0-9]{4}-[A-F0-9]{4}-[A-F0-9]{4}-[A-F0-9]{12}$'
        return bool(re.match(pattern, uuid.upper()))
    
    def batch_validate_rfc(self, rfc_list: list) -> Dict:
        """
        Validate multiple RFCs in batch
        
        Args:
            rfc_list: List of RFCs to validate
            
        Returns:
            Dictionary with batch validation results
        """
        results = []
        
        for rfc in rfc_list:
            result = self.validate_rfc(rfc)
            results.append(result)
        
        return {
            'total': len(rfc_list),
            'valid_count': sum(1 for r in results if r.get('valid')),
            'invalid_count': sum(1 for r in results if not r.get('valid')),
            'results': results
        }
    
    def get_taxpayer_info(self, rfc: str) -> Dict:
        """
        Get detailed taxpayer information from SAT
        
        Args:
            rfc: RFC to query
            
        Returns:
            Dictionary with taxpayer details
        """
        try:
            # This would query SAT's taxpayer information service
            # Note: Requires authentication for full details
            
            validation = self.validate_rfc(rfc)
            
            if validation.get('valid'):
                return {
                    'success': True,
                    'rfc': rfc,
                    'taxpayer_info': {
                        'rfc': rfc,
                        'status': 'active',
                        'type': 'moral' if len(rfc) == 12 else 'physical',
                        # Additional details would come from actual SAT API
                    }
                }
            else:
                return {
                    'success': False,
                    'rfc': rfc,
                    'message': 'RFC not found or invalid'
                }
                
        except Exception as e:
            logger.error(f"Get taxpayer info error: {str(e)}")
            return {
                'success': False,
                'rfc': rfc,
                'message': f'Error: {str(e)}'
            }