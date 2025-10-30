# app/api/v1/validation.py
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import User
from app.schemas.schemas import (
    RFCValidationRequest,
    RFCValidationResponse,
    CFDIValidationRequest,
    CFDIValidationResponse,
    CFDIFullValidationRequest,
    CFDIFullValidationResponse,
    BatchRFCValidationRequest,
    BatchRFCValidationResponse,
    TaxpayerInfoRequest,
    TaxpayerInfoResponse
)
from app.services.validation_service import ValidationService
from app.services.sat_service import SATValidationService

router = APIRouter()
validation_service = ValidationService()
sat_service = SATValidationService()

@router.post("/rfc", response_model=RFCValidationResponse)
async def validate_rfc(
    request: RFCValidationRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Validate RFC (Mexican Tax ID) against SAT database
    
    This endpoint:
    1. Validates RFC format
    2. Queries SAT API to verify RFC exists and is active
    3. Returns validation status and details
    """
    rfc = request.rfc.upper().strip()
    
    # Validate format first
    format_valid = validation_service.validate_rfc_format(rfc)
    
    if not format_valid:
        return {
            'rfc': rfc,
            'is_valid': False,
            'format_valid': False,
            'sat_verified': False,
            'message': 'Invalid RFC format. RFC must be 12-13 alphanumeric characters.',
            'details': None
        }
    
    # Validate against SAT API
    sat_result = sat_service.validate_rfc(rfc)
    
    return {
        'rfc': rfc,
        'is_valid': sat_result.get('valid', False),
        'format_valid': True,
        'sat_verified': sat_result.get('success', False),
        'message': sat_result.get('message', 'Validation completed'),
        'details': sat_result.get('details')
    }

@router.post("/cfdi", response_model=CFDIValidationResponse)
async def validate_cfdi(
    request: CFDIValidationRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Validate CFDI (UUID) format and check against SAT database (simple validation)
    
    This endpoint validates the CFDI UUID without requiring additional parameters.
    For full validation with RFC and amount, use /cfdi/full endpoint.
    """
    cfdi = request.cfdi.upper().strip()
    
    # Validate UUID format
    format_valid = validation_service.validate_cfdi_format(cfdi)
    
    if not format_valid:
        return {
            'cfdi': cfdi,
            'is_valid': False,
            'format_valid': False,
            'sat_verified': False,
            'message': 'Invalid CFDI format. CFDI must be a valid UUID.',
            'details': None
        }
    
    # Validate against SAT API (simple)
    sat_result = sat_service.validate_cfdi_simple(cfdi)
    
    return {
        'cfdi': cfdi,
        'is_valid': sat_result.get('valid', False),
        'format_valid': True,
        'sat_verified': sat_result.get('success', False),
        'message': sat_result.get('message', 'Validation completed'),
        'details': sat_result.get('details')
    }

@router.post("/cfdi/full", response_model=CFDIFullValidationResponse)
async def validate_cfdi_full(
    request: CFDIFullValidationRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Full CFDI validation with all required parameters
    
    This endpoint performs complete CFDI validation using:
    - UUID
    - Issuer RFC (RFC Emisor)
    - Receiver RFC (RFC Receptor)
    - Total amount
    
    Provides detailed validation results from SAT SOAP service.
    """
    cfdi = request.cfdi.upper().strip()
    rfc_emisor = request.rfc_emisor.upper().strip()
    rfc_receptor = request.rfc_receptor.upper().strip()
    total = request.total
    
    # Validate all formats
    cfdi_format_valid = validation_service.validate_cfdi_format(cfdi)
    emisor_format_valid = validation_service.validate_rfc_format(rfc_emisor)
    receptor_format_valid = validation_service.validate_rfc_format(rfc_receptor)
    
    if not all([cfdi_format_valid, emisor_format_valid, receptor_format_valid]):
        errors = []
        if not cfdi_format_valid:
            errors.append('Invalid CFDI UUID format')
        if not emisor_format_valid:
            errors.append('Invalid issuer RFC format')
        if not receptor_format_valid:
            errors.append('Invalid receiver RFC format')
        
        return {
            'cfdi': cfdi,
            'is_valid': False,
            'sat_verified': False,
            'message': '; '.join(errors),
            'details': None,
            'estado': None,
            'fecha_emision': None,
            'fecha_cancelacion': None
        }
    
    # Validate against SAT API (full validation)
    sat_result = sat_service.validate_cfdi(cfdi, rfc_emisor, rfc_receptor, total)
    
    details = sat_result.get('details', {})
    
    return {
        'cfdi': cfdi,
        'is_valid': sat_result.get('valid', False),
        'sat_verified': sat_result.get('success', False),
        'message': sat_result.get('message', 'Validation completed'),
        'details': details,
        'estado': details.get('estado') if details else None,
        'fecha_emision': details.get('fecha_emision') if details else None,
        'fecha_cancelacion': details.get('fecha_cancelacion') if details else None
    }

@router.post("/rfc/batch", response_model=BatchRFCValidationResponse)
async def validate_rfc_batch(
    request: BatchRFCValidationRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Validate multiple RFCs in a single request
    
    Useful for bulk validation operations.
    Maximum 50 RFCs per request.
    """
    if len(request.rfc_list) > 50:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Maximum 50 RFCs allowed per batch request"
        )
    
    # Perform batch validation
    result = sat_service.batch_validate_rfc(request.rfc_list)
    
    return {
        'total': result['total'],
        'valid_count': result['valid_count'],
        'invalid_count': result['invalid_count'],
        'results': result['results']
    }

@router.post("/taxpayer-info", response_model=TaxpayerInfoResponse)
async def get_taxpayer_info(
    request: TaxpayerInfoRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get detailed taxpayer information from SAT
    
    Returns additional information about the taxpayer if available.
    """
    rfc = request.rfc.upper().strip()
    
    # Validate format
    if not validation_service.validate_rfc_format(rfc):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid RFC format"
        )
    
    # Get taxpayer info
    result = sat_service.get_taxpayer_info(rfc)
    
    if not result.get('success'):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=result.get('message', 'Taxpayer information not found')
        )
    
    return {
        'rfc': rfc,
        'taxpayer_info': result.get('taxpayer_info'),
        'message': 'Taxpayer information retrieved successfully'
    }

@router.post("/certificate-status")
async def check_certificate_status(
    request: RFCValidationRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Check the certificate status of an RFC
    
    Verifies if the RFC has valid digital certificates for issuing CFDIs.
    """
    rfc = request.rfc.upper().strip()
    
    # Validate format
    if not validation_service.validate_rfc_format(rfc):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid RFC format"
        )
    
    # Check certificate status
    result = sat_service.verify_certificate_status(rfc)
    
    return result