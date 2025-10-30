# app/schemas/schemas.py
from pydantic import BaseModel, EmailStr, Field, validator
from typing import Dict, Optional, List
from datetime import datetime

# User Schemas
class UserBase(BaseModel):
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=50)
    full_name: Optional[str] = None

class UserCreate(UserBase):
    password: str = Field(..., min_length=8)

class UserLogin(BaseModel):
    username: str
    password: str

class UserResponse(UserBase):
    id: int
    is_active: bool
    is_verified: bool
    created_at: datetime
    
    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

class TokenData(BaseModel):
    username: Optional[str] = None

# Receipt Schemas
class ReceiptLineItemBase(BaseModel):
    description: Optional[str] = None
    quantity: Optional[float] = None
    unit_price: Optional[float] = None
    total_price: Optional[float] = None
    tax_rate: Optional[float] = None
    tax_amount: Optional[float] = None

class ReceiptLineItemResponse(ReceiptLineItemBase):
    id: int
    receipt_id: int
    created_at: datetime
    
    class Config:
        from_attributes = True

class ReceiptBase(BaseModel):
    rfc: Optional[str] = None
    cfdi: Optional[str] = None
    business_name: Optional[str] = None
    business_address: Optional[str] = None
    receipt_number: Optional[str] = None
    receipt_date: Optional[datetime] = None
    subtotal: Optional[float] = None
    tax_amount: Optional[float] = None
    total_amount: Optional[float] = None
    currency: str = "MXN"
    payment_method: Optional[str] = None

class ReceiptUpload(BaseModel):
    file_base64: Optional[str] = None
    file_type: str = Field(..., pattern="^(image|pdf|xml)$")

class ReceiptResponse(ReceiptBase):
    id: int
    user_id: int
    original_filename: Optional[str]
    status: str
    is_validated: bool
    rfc_validated: bool
    cfdi_validated: bool
    ocr_confidence: Optional[float]
    created_at: datetime
    updated_at: datetime
    line_items: List[ReceiptLineItemResponse] = []
    
    class Config:
        from_attributes = True

class ReceiptListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    receipts: List[ReceiptResponse]

class ReceiptStatusResponse(BaseModel):
    id: int
    status: str
    processing_started_at: Optional[datetime]
    processing_completed_at: Optional[datetime]
    is_validated: bool
    
    class Config:
        from_attributes = True

# Validation Schemas
class RFCValidationRequest(BaseModel):
    rfc: str = Field(..., min_length=12, max_length=13)

class RFCValidationResponse(BaseModel):
    rfc: str
    is_valid: bool
    format_valid: bool
    sat_verified: bool
    message: str
    details: Optional[Dict] = None

class CFDIValidationRequest(BaseModel):
    cfdi: str

class CFDIValidationResponse(BaseModel):
    cfdi: str
    is_valid: bool
    format_valid: bool
    sat_verified: bool
    message: str
    details: Optional[Dict] = None

class CFDIFullValidationRequest(BaseModel):
    cfdi: str
    rfc_emisor: str = Field(..., min_length=12, max_length=13)
    rfc_receptor: str = Field(..., min_length=12, max_length=13)
    total: float = Field(..., gt=0)

class CFDIFullValidationResponse(BaseModel):
    cfdi: str
    is_valid: bool
    sat_verified: bool
    message: str
    details: Optional[Dict] = None
    estado: Optional[str] = None
    fecha_emision: Optional[datetime] = None
    fecha_cancelacion: Optional[datetime] = None

class BatchRFCValidationRequest(BaseModel):
    rfc_list: List[str] = Field(..., max_items=50)

class BatchRFCValidationResponse(BaseModel):
    total: int
    valid_count: int
    invalid_count: int
    results: List[Dict]

class TaxpayerInfoRequest(BaseModel):
    rfc: str = Field(..., min_length=12, max_length=13)

class TaxpayerInfoResponse(BaseModel):
    rfc: str
    taxpayer_info: Dict
    message: str

# Export Schemas
class ExportRequest(BaseModel):
    format: str = Field(..., pattern="^(csv|json)$")
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None

# Message Schemas
class MessageResponse(BaseModel):
    message: str
    detail: Optional[str] = None
    
class ErrorResponse(BaseModel):
    error: str
    detail: Optional[str] = None
    status_code: int