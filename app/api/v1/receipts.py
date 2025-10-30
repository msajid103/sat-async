# app/api/v1/receipts.py
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Query, Request
from sqlalchemy.orm import Session
from typing import List, Optional
import os
import base64
import shutil
from datetime import datetime
import logging
import csv
import json
from io import StringIO

from app.core.database import get_db
from app.core.security import get_current_user
from app.core.config import settings
from app.models.models import User, Receipt, ReceiptLineItem, AuditLog
from app.schemas.schemas import (
    ReceiptResponse,
    ReceiptListResponse,
    ReceiptStatusResponse,
    MessageResponse
)
from app.services.ocr_service import OCRService
from app.services.validation_service import ValidationService
from app.services.sat_service import SATValidationService

router = APIRouter()
logger = logging.getLogger(__name__)
ocr_service = OCRService()
validation_service = ValidationService()
sat_service = SATValidationService()

@router.post("/upload", response_model=ReceiptResponse, status_code=status.HTTP_201_CREATED)
async def upload_receipt(
    file: UploadFile = File(...),
    request: Request = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Upload and process a receipt file
    
    Supports: JPEG, PNG, PDF, XML files
    """
    # Validate file extension
    file_ext = file.filename.split('.')[-1].lower()
    if file_ext not in settings.ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type not allowed. Supported: {', '.join(settings.ALLOWED_EXTENSIONS)}"
        )
    
    # Create user-specific upload directory
    user_upload_dir = os.path.join(settings.UPLOAD_FOLDER, str(current_user.id))
    os.makedirs(user_upload_dir, exist_ok=True)
    
    # Save uploaded file
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{timestamp}_{file.filename}"
    file_path = os.path.join(user_upload_dir, filename)
    
    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        logger.error(f"Failed to save file: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to save uploaded file"
        )
    
    # Determine file type
    if file_ext in ['jpg', 'jpeg', 'png']:
        file_type = 'image'
    elif file_ext == 'pdf':
        file_type = 'pdf'
    else:
        file_type = 'xml'
    
    # Create receipt record
    receipt = Receipt(
        user_id=current_user.id,
        original_filename=file.filename,
        file_path=file_path,
        file_type=file_type,
        status='processing',
        processing_started_at=datetime.utcnow()
    )
    
    db.add(receipt)
    db.commit()
    db.refresh(receipt)
    
    # Process the receipt
    try:
        if file_type == 'image':
            ocr_result = ocr_service.process_image(file_path)
        elif file_type == 'pdf':
            ocr_result = ocr_service.process_pdf(file_path)
        else:
            # For XML files, read directly
            with open(file_path, 'r', encoding='utf-8') as f:
                xml_content = f.read()
            ocr_result = {
                'raw_text': xml_content,
                'confidence': 1.0,
                'extracted_data': {}  # TODO: Parse XML for CFDI data
            }
        
        # Update receipt with OCR results
        receipt.raw_ocr_text = ocr_result.get('raw_text', '')
        receipt.ocr_confidence = ocr_result.get('confidence', 0.0)
        
        # Extract and save structured data
        extracted_data = ocr_result.get('extracted_data', {})
        receipt.rfc = extracted_data.get('rfc')
        receipt.cfdi = extracted_data.get('cfdi')
        receipt.business_name = extracted_data.get('business_name')
        receipt.receipt_number = extracted_data.get('receipt_number')
        receipt.receipt_date = extracted_data.get('receipt_date')
        receipt.subtotal = extracted_data.get('subtotal')
        receipt.tax_amount = extracted_data.get('tax_amount')
        receipt.total_amount = extracted_data.get('total_amount')
        receipt.payment_method = extracted_data.get('payment_method')
        
        # Validate RFC if present
        if receipt.rfc:
            rfc_valid = validation_service.validate_rfc_format(receipt.rfc)
            receipt.rfc_validated = rfc_valid
        
        # Add line items
        line_items = extracted_data.get('line_items', [])
        for item_data in line_items:
            line_item = ReceiptLineItem(
                receipt_id=receipt.id,
                description=item_data.get('description'),
                quantity=item_data.get('quantity'),
                unit_price=item_data.get('unit_price'),
                total_price=item_data.get('total_price')
            )
            db.add(line_item)
        
        # Validate receipt data
        validation_errors = validation_service.validate_receipt_data(receipt)
        receipt.validation_errors = validation_errors
        receipt.is_validated = len(validation_errors) == 0
        
        receipt.status = 'completed'
        receipt.processing_completed_at = datetime.utcnow()
        
    except Exception as e:
        logger.error(f"Receipt processing failed: {str(e)}")
        receipt.status = 'failed'
        receipt.validation_errors = {'error': str(e)}
    
    db.commit()
    db.refresh(receipt)
    
    # Log activity
    audit_log = AuditLog(
        user_id=current_user.id,
        action="receipt_uploaded",
        resource_type="receipt",
        resource_id=receipt.id,
        details={'filename': file.filename, 'status': receipt.status},
        ip_address=request.client.host if request else None,
        user_agent=request.headers.get("user-agent") if request else None
    )
    db.add(audit_log)
    db.commit()
    
    logger.info(f"Receipt processed: ID={receipt.id}, Status={receipt.status}")
    
    return receipt

@router.get("/", response_model=ReceiptListResponse)
async def list_receipts(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    List all receipts for the current user with pagination
    """
    query = db.query(Receipt).filter(Receipt.user_id == current_user.id)
    
    if status:
        query = query.filter(Receipt.status == status)
    
    # Get total count
    total = query.count()
    
    # Apply pagination
    receipts = query.order_by(Receipt.created_at.desc())\
        .offset((page - 1) * page_size)\
        .limit(page_size)\
        .all()
    
    return {
        'total': total,
        'page': page,
        'page_size': page_size,
        'receipts': receipts
    }

@router.get("/{receipt_id}", response_model=ReceiptResponse)
async def get_receipt(
    receipt_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get detailed information about a specific receipt
    """
    receipt = db.query(Receipt).filter(
        Receipt.id == receipt_id,
        Receipt.user_id == current_user.id
    ).first()
    
    if not receipt:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Receipt not found"
        )
    
    return receipt

@router.get("/{receipt_id}/status", response_model=ReceiptStatusResponse)
async def get_receipt_status(
    receipt_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get processing status of a receipt
    """
    receipt = db.query(Receipt).filter(
        Receipt.id == receipt_id,
        Receipt.user_id == current_user.id
    ).first()
    
    if not receipt:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Receipt not found"
        )
    
    return receipt

@router.delete("/{receipt_id}", response_model=MessageResponse)
async def delete_receipt(
    receipt_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Delete a receipt and its associated file
    """
    receipt = db.query(Receipt).filter(
        Receipt.id == receipt_id,
        Receipt.user_id == current_user.id
    ).first()
    
    if not receipt:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Receipt not found"
        )
    
    # Delete physical file
    if receipt.file_path and os.path.exists(receipt.file_path):
        try:
            os.remove(receipt.file_path)
        except Exception as e:
            logger.error(f"Failed to delete file: {str(e)}")
    
    # Delete database record (cascade will handle line items)
    db.delete(receipt)
    
    # Log deletion
    audit_log = AuditLog(
        user_id=current_user.id,
        action="receipt_deleted",
        resource_type="receipt",
        resource_id=receipt_id,
        ip_address=request.client.host,
        user_agent=request.headers.get("user-agent")
    )
    db.add(audit_log)
    
    db.commit()
    
    logger.info(f"Receipt deleted: ID={receipt_id}")
    
    return {
        'message': 'Receipt deleted successfully',
        'detail': f'Receipt ID {receipt_id} has been removed'
    }

@router.get("/export/csv")
async def export_receipts_csv(
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Export receipts as CSV file
    """
    query = db.query(Receipt).filter(Receipt.user_id == current_user.id)
    
    if start_date:
        query = query.filter(Receipt.created_at >= start_date)
    if end_date:
        query = query.filter(Receipt.created_at <= end_date)
    
    receipts = query.all()
    
    # Create CSV
    output = StringIO()
    writer = csv.writer(output)
    
    # Write header
    writer.writerow([
        'ID', 'RFC', 'CFDI', 'Business Name', 'Receipt Number',
        'Date', 'Subtotal', 'Tax', 'Total', 'Currency',
        'Payment Method', 'Status', 'Created At'
    ])
    
    # Write data
    for receipt in receipts:
        writer.writerow([
            receipt.id,
            receipt.rfc or '',
            receipt.cfdi or '',
            receipt.business_name or '',
            receipt.receipt_number or '',
            receipt.receipt_date.strftime('%Y-%m-%d') if receipt.receipt_date else '',
            receipt.subtotal or '',
            receipt.tax_amount or '',
            receipt.total_amount or '',
            receipt.currency or 'MXN',
            receipt.payment_method or '',
            receipt.status,
            receipt.created_at.strftime('%Y-%m-%d %H:%M:%S')
        ])
    
    from fastapi.responses import StreamingResponse
    output.seek(0)
    
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={
            "Content-Disposition": f"attachment; filename=receipts_{datetime.now().strftime('%Y%m%d')}.csv"
        }
    )

@router.get("/export/json")
async def export_receipts_json(
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Export receipts as JSON file
    """
    query = db.query(Receipt).filter(Receipt.user_id == current_user.id)
    
    if start_date:
        query = query.filter(Receipt.created_at >= start_date)
    if end_date:
        query = query.filter(Receipt.created_at <= end_date)
    
    receipts = query.all()
    
    # Convert to dict
    data = []
    for receipt in receipts:
        receipt_dict = {
            'id': receipt.id,
            'rfc': receipt.rfc,
            'cfdi': receipt.cfdi,
            'business_name': receipt.business_name,
            'receipt_number': receipt.receipt_number,
            'receipt_date': receipt.receipt_date.isoformat() if receipt.receipt_date else None,
            'subtotal': float(receipt.subtotal) if receipt.subtotal else None,
            'tax_amount': float(receipt.tax_amount) if receipt.tax_amount else None,
            'total_amount': float(receipt.total_amount) if receipt.total_amount else None,
            'currency': receipt.currency,
            'payment_method': receipt.payment_method,
            'status': receipt.status,
            'is_validated': receipt.is_validated,
            'created_at': receipt.created_at.isoformat(),
            'line_items': [
                {
                    'description': item.description,
                    'quantity': float(item.quantity) if item.quantity else None,
                    'unit_price': float(item.unit_price) if item.unit_price else None,
                    'total_price': float(item.total_price) if item.total_price else None
                }
                for item in receipt.line_items
            ]
        }
        data.append(receipt_dict)
    
    from fastapi.responses import StreamingResponse
    json_str = json.dumps(data, indent=2, ensure_ascii=False)
    
    return StreamingResponse(
        iter([json_str]),
        media_type="application/json",
        headers={
            "Content-Disposition": f"attachment; filename=receipts_{datetime.now().strftime('%Y%m%d')}.json"
        }
    )