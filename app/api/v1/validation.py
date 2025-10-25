# app/api/v1/validation.py
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import User
from app.schemas.schemas import (
    RFCValidationRequest,
    RFCValidationResponse,
    CFDIValidationRequest,
    CFDIValidationResponse
)
from app.services.validation_service import ValidationService

router = APIRouter()
validation_service = ValidationService()

@router.post("/rfc", response_model=RFCValidationResponse)
async def validate_rfc(
    request: RFCValidationRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Validate RFC (Mexican Tax ID) format
    
    Note: SAT API validation is not implemented yet.
    This endpoint only validates the format.
    """
    rfc = request.rfc.upper().strip()
    
    # Validate format
    format_valid = validation_service.validate_rfc_format(rfc)
    
    if not format_valid:
        return {
            'rfc': rfc,
            'is_valid': False,
            'format_valid': False,
            'message': 'Invalid RFC format. RFC must be 12-13 alphanumeric characters.'
        }
    
    # TODO: Implement SAT API validation when available
    return {
        'rfc': rfc,
        'is_valid': format_valid,
        'format_valid': format_valid,
        'message': 'RFC format is valid. SAT verification pending implementation.'
    }

@router.post("/cfdi", response_model=CFDIValidationResponse)
async def validate_cfdi(
    request: CFDIValidationRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Validate CFDI (UUID) format
    
    Note: SAT API validation is not implemented yet.
    This endpoint only validates the format.
    """
    cfdi = request.cfdi.upper().strip()
    
    # Validate UUID format
    format_valid = validation_service.validate_cfdi_format(cfdi)
    
    if not format_valid:
        return {
            'cfdi': cfdi,
            'is_valid': False,
            'message': 'Invalid CFDI format. CFDI must be a valid UUID.'
        }
    
    # TODO: Implement SAT API validation when available
    return {
        'cfdi': cfdi,
        'is_valid': format_valid,
        'message': 'CFDI format is valid. SAT verification pending implementation.'
    }