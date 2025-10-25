# OCR Receipt Backend System

A production-ready FastAPI backend for processing, validating, and managing Mexican retail receipt data using OCR technology.

## 🚀 Features

- ✅ Receipt OCR processing (Images, PDFs, XML)
- ✅ Google Cloud Vision API integration
- ✅ PostgreSQL database with complete schema
- ✅ JWT-based authentication (OAuth2)
- ✅ RFC and CFDI validation
- ✅ CSV/JSON data export
- ✅ Multi-language support (English/Spanish)
- ✅ Docker containerization
- ✅ RESTful API with comprehensive documentation

## 📋 Requirements

- Python 3.11+
- PostgreSQL 15+
- Google Cloud Vision API credentials
- Docker & Docker Compose (optional)

## 🛠️ Installation

### Option 1: Local Setup

1. **Clone the repository**
```bash
git clone <repository-url>
cd receipt-ocr-backend
```

2. **Create virtual environment**
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Setup PostgreSQL database**
```bash
# Create database
createdb receipt_ocr_db

# Or using psql
psql -U postgres
CREATE DATABASE receipt_ocr_db;
```

5. **Configure environment variables**
```bash
cp .env.example .env
# Edit .env with your configuration
```

6. **Setup Google Cloud Vision**
- Create a project in Google Cloud Console
- Enable Vision API
- Download credentials JSON file
- Place it in `credentials/google-vision-credentials.json`
- Update path in `.env` file

7. **Run the application**
```bash
uvicorn main:app --reload
```

The API will be available at `http://localhost:8000`

### Option 2: Docker Setup

1. **Clone and configure**
```bash
git clone <repository-url>
cd receipt-ocr-backend
cp .env.example .env
```

2. **Place Google credentials**
```bash
mkdir credentials
# Copy your google-vision-credentials.json to credentials/
```

3. **Start services**
```bash
docker-compose up -d
```

4. **View logs**
```bash
docker-compose logs -f api
```

## 📁 Project Structure

```
receipt-ocr-backend/
├── main.py                      # Application entry point
├── requirements.txt             # Python dependencies
├── Dockerfile                   # Docker configuration
├── docker-compose.yml          # Docker Compose setup
├── .env.example                # Environment variables template
├── README.md                   # This file
│
├── app/
│   ├── api/
│   │   └── v1/
│   │       ├── auth.py         # Authentication endpoints
│   │       ├── receipts.py     # Receipt processing endpoints
│   │       └── validation.py   # Validation endpoints
│   │
│   ├── core/
│   │   ├── config.py          # Configuration management
│   │   ├── database.py        # Database connection
│   │   └── security.py        # Security utilities
│   │
│   ├── models/
│   │   └── models.py          # SQLAlchemy models
│   │
│   ├── schemas/
│   │   └── schemas.py         # Pydantic schemas
│   │
│   └── services/
│       ├── ocr_service.py     # OCR processing
│       └── validation_service.py  # Data validation
│
├── uploads/                    # Uploaded files directory
└── credentials/               # Google Cloud credentials
```

## 🔑 API Endpoints

### Authentication

- `POST /api/v1/auth/register` - Register new user
- `POST /api/v1/auth/login` - User login
- `POST /api/v1/auth/refresh` - Refresh access token
- `GET /api/v1/auth/me` - Get current user info

### Receipts

- `POST /api/v1/receipts/upload` - Upload and process receipt
- `GET /api/v1/receipts/` - List all receipts (paginated)
- `GET /api/v1/receipts/{id}` - Get receipt details
- `GET /api/v1/receipts/{id}/status` - Get processing status
- `DELETE /api/v1/receipts/{id}` - Delete receipt
- `GET /api/v1/receipts/export/csv` - Export as CSV
- `GET /api/v1/receipts/export/json` - Export as JSON

### Validation

- `POST /api/v1/validation/rfc` - Validate RFC format
- `POST /api/v1/validation/cfdi` - Validate CFDI format

## 📖 API Documentation

Once the server is running, access:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **OpenAPI JSON**: http://localhost:8000/openapi.json

## 🔐 Authentication Flow

1. **Register a user**
```bash
curl -X POST "http://localhost:8000/api/v1/auth/register" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "username": "testuser",
    "password": "SecurePass123",
    "full_name": "Test User"
  }'
```

2. **Login to get tokens**
```bash
curl -X POST "http://localhost:8000/api/v1/auth/login" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "testuser",
    "password": "SecurePass123"
  }'
```

3. **Use access token for protected endpoints**
```bash
curl -X GET "http://localhost:8000/api/v1/receipts/" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

## 📤 Upload Receipt Example

```bash
curl -X POST "http://localhost:8000/api/v1/receipts/upload" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -F "file=@/path/to/receipt.jpg"
```

## 🗄️ Database Schema

### Users Table
- User authentication and profile information
- Relationships to receipts and audit logs

### Receipts Table
- Complete receipt metadata
- OCR results and extracted data
- Validation status and errors
- File references

### Receipt Line Items Table
- Individual items from receipts
- Quantity, price, and tax information

### Audit Logs Table
- User activity tracking
- System events logging

## 🔧 Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | PostgreSQL connection string | Required |
| `SECRET_KEY` | JWT secret key | Required |
| `GOOGLE_APPLICATION_CREDENTIALS` | Path to Google credentials | Required |
| `HOST` | Server host | 0.0.0.0 |
| `PORT` | Server port | 8000 |
| `DEBUG` | Debug mode | True |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Token expiration | 30 |
| `UPLOAD_FOLDER` | Upload directory | uploads |

## 🧪 Testing

### Run Tests
```bash
pytest
```

### Test with Sample Data
```bash
# Upload test receipt
curl -X POST "http://localhost:8000/api/v1/receipts/upload" \
  -H "Authorization: Bearer TOKEN" \
  -F "file=@test_receipt.jpg"
```

## 📊 OCR Data Extraction

The system automatically extracts:

- ✅ RFC (Tax Identification Number)
- ✅ CFDI codes (UUID)
- ✅ Business name and address
- ✅ Receipt number/folio
- ✅ Date and time
- ✅ Subtotal, tax, and total amounts
- ✅ Payment method
- ✅ Line items (description, quantity, price)

## 🚨 Error Handling

All endpoints return standardized error responses:

```json
{
  "error": "Error type",
  "detail": "Detailed error message",
  "status_code": 400
}
```

## 🔒 Security Features

- ✅ JWT-based authentication
- ✅ Password hashing (bcrypt)
- ✅ SQL injection protection
- ✅ Input validation and sanitization
- ✅ Rate limiting ready
- ✅ CORS configuration
- ✅ Secure file upload handling

## 📈 Performance Considerations

- Database connection pooling
- Efficient query optimization
- Async request handling
- File size limitations
- Response pagination

## 🌍 Localization

The system supports:
- English (en)
- Spanish (es)

Error messages and responses adapt to the user's language preference.

## 🔄 Future Enhancements

- [ ] SAT Mexico API integration
- [ ] Email notifications
- [ ] Batch processing
- [ ] Advanced search filters
- [ ] Receipt templates
- [ ] Mobile SDK
- [ ] WebSocket support for real-time updates

## 📝 Development Notes

### Database Migrations

```bash
# Create migration
alembic revision --autogenerate -m "description"

# Run migrations
alembic upgrade head

# Rollback
alembic downgrade -1
```

### Adding New Endpoints

1. Create route in `app/api/v1/`
2. Define schemas in `app/schemas/schemas.py`
3. Update models if needed
4. Test with Swagger UI

## 🐛 Troubleshooting

### Database Connection Issues
```bash
# Check PostgreSQL is running
sudo systemctl status postgresql

# Test connection
psql -U postgres -d receipt_ocr_db
```

### Google Vision API Errors
- Verify credentials file path
- Check API is enabled in GCP
- Verify billing is enabled

### Docker Issues
```bash
# Rebuild containers
docker-compose down
docker-compose build --no-cache
docker-compose up -d
```

## 📞 Support

For issues and questions:
- Check documentation: http://localhost:8000/docs
- Review error logs
- Verify environment configuration

## 📄 License

This project is proprietary software developed for internal use.

## 👥 Contributors

Development team and maintainers information.

---

**Version**: 1.0.0  
**Last Updated**: October 2025