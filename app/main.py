from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from app.database import engine, Base
from app.routers import auth, transactions, budgets

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Finance Tracker")
app.mount("/static", StaticFiles(directory="static"), name="static")

app.include_router(auth.router)
app.include_router(transactions.router)
app.include_router(budgets.router)
