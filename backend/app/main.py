from fastapi import FastAPI

app = FastAPI(title="WhatsApp SaaS API")


@app.get("/")
def root():
    return {"message": "WhatsApp SaaS API is running"}


