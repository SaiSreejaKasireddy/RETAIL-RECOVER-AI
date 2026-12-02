from fastapi import FastAPI

from app.routes.auth import router as auth_router
from app.routes.complaints import router as complaints_router
from app.routes.customers import router as customers_router
from app.routes.orders import router as orders_router

app = FastAPI(title="RETAIL RECOVER AI API")
app.include_router(auth_router)
app.include_router(customers_router)
app.include_router(orders_router)
app.include_router(complaints_router)


@app.get("/")
def read_root() -> dict[str, str]:
    return {"message": "Welcome to RETAIL RECOVER AI"}


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}
