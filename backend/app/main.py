from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.core.config import settings
from app.core.database import Base, engine
from app.api import auth, users, breweries, recipes, batches, inventory, inventory_history, tasting, dashboard
from app.models import user as user_model, brewery as brewery_model, recipe as recipe_model, batch as batch_model, inventory as inventory_model, tasting as tasting_model, audit as audit_model, login_attempt as login_attempt_model
import os

app = FastAPI(title="BrewTrack - 精酿啤酒配方与酿造追踪系统", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

Base.metadata.create_all(bind=engine)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(breweries.router)
app.include_router(recipes.router)
app.include_router(batches.router)
app.include_router(inventory.router)
app.include_router(inventory_history.router)
app.include_router(tasting.router)
app.include_router(dashboard.router)

try:
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    if os.path.isdir(settings.UPLOAD_DIR):
        app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")
except OSError:
    pass


@app.get("/api/health")
def health_check():
    return {"status": "ok", "service": "brewtrack"}
