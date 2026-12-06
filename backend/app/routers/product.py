from backend.app.main import app
from fastapi import HTTPException

@app.get("product/{id}", status_code=200)
def product(id):
    pass
