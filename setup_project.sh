#!/bin/bash
# setup_project.sh - Create complete project folder structure

echo "Creating OCR Receipt Backend project structure..."

# Create main directories
mkdir -p app/api/v1
mkdir -p app/core
mkdir -p app/models
mkdir -p app/schemas
mkdir -p app/services
mkdir -p uploads
mkdir -p credentials
mkdir -p tests
mkdir -p docs

# Create __init__.py files for Python packages
touch app/__init__.py
touch app/api/__init__.py
touch app/api/v1/__init__.py
touch app/core/__init__.py
touch app/models/__init__.py
touch app/schemas/__init__.py
touch app/services/__init__.py
touch tests/__init__.py

# Create .gitkeep files for empty directories
touch uploads/.gitkeep
touch credentials/.gitkeep

# Create empty test files
touch tests/test_auth.py
touch tests/test_receipts.py
touch tests/test_validation.py

echo "✓ Project structure created successfully!"
echo ""
echo "Next steps:"
echo "1. Copy your Google Cloud Vision credentials to: credentials/google-vision-credentials.json"
echo "2. Copy .env.example to .env and configure your settings"
echo "3. Install dependencies: pip install -r requirements.txt"
echo "4. Setup PostgreSQL database"
echo "5. Run the application: uvicorn main:app --reload"
echo ""
echo "Project structure:"
tree -L 3 -I '__pycache__|*.pyc|venv'