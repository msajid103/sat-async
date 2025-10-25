from fastapi import FastAPI
import uvicorn

app = FastAPI(title="SAT Async OCR Backend", version="1.0.0")

@app.get("/")
async def root():
    return {"message": "SAT Async OCR Backend is running"}

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)