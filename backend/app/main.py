from fastapi import FastAPI

from backend.app.routers import auth, channel, tenant, user

app = FastAPI(title="WhatsApp SaaS API")

app.include_router(auth.router)
app.include_router(tenant.router)
app.include_router(user.router)
app.include_router(channel.router)


@app.get("/")
def root():
    return {"message": "WhatsApp SaaS API is running"}
