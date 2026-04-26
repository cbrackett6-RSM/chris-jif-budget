from fastapi import FastAPI
from fastapi.responses import RedirectResponse

from app.auth.routes import router as auth_router
from app.database import Base, engine
from app.transactions.routes import router as transactions_router


app = FastAPI(title="Household Budget App")


@app.on_event("startup")
def on_startup():
    Base.metadata.create_all(bind=engine)


app.include_router(auth_router)
app.include_router(transactions_router)


@app.get("/")
def root():
    return RedirectResponse(url="/transactions")
