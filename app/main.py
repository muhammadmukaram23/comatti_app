from fastapi import FastAPI
from app.routers import members
from app.routers import roscas
from app.routers import rosca_member
from app.routers import member_payments
from app.routers import transactions

app = FastAPI(
    title="Commit app API",
    description="Commite API",
    version="v0"
)
# app.include_router(airlines.router)
app.include_router(members.router)
app.include_router(roscas.router)
app.include_router(rosca_member.router)
app.include_router(member_payments.router)
app.include_router(transactions.router)
