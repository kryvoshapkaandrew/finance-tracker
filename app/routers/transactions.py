from fastapi import APIRouter, Depends, HTTPException, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from sqlalchemy import func, extract
from typing import Optional
from datetime import datetime, timezone
from uuid import UUID
from decimal import Decimal
from app.database import get_db
from app.models import Transaction, Category, User, TransactionType
from app.auth import decode_token

router = APIRouter(tags=["transactions"])
templates = Jinja2Templates(directory="templates")


def get_current_user(request: Request, db: Session) -> User:
    token = request.cookies.get("access_token")
    if not token:
        raise HTTPException(status_code=401)
    user_id = decode_token(token)
    if not user_id:
        raise HTTPException(status_code=401)
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=401)
    return user


# ── DASHBOARD ─────────────────────────────────────────
@router.get("/", response_class=HTMLResponse)
def dashboard(request: Request, db: Session = Depends(get_db)):
    try:
        user = get_current_user(request, db)
    except HTTPException:
        return RedirectResponse(url="/auth/login", status_code=302)

    now = datetime.now(timezone.utc)
    current_month = now.strftime("%Y-%m")

    transactions = (
        db.query(Transaction)
        .filter(Transaction.user_id == user.id)
        .order_by(Transaction.date.desc())
        .limit(10)
        .all()
    )

    total_income = db.query(func.sum(Transaction.amount)).filter(
        Transaction.user_id == user.id,
        Transaction.type == TransactionType.income,
        func.to_char(Transaction.date, 'YYYY-MM') == current_month
    ).scalar() or Decimal("0")

    total_expense = db.query(func.sum(Transaction.amount)).filter(
        Transaction.user_id == user.id,
        Transaction.type == TransactionType.expense,
        func.to_char(Transaction.date, 'YYYY-MM') == current_month
    ).scalar() or Decimal("0")

    balance = total_income - total_expense

    categories = db.query(Category).filter(Category.user_id == user.id).all()

    # Spending by category this month
    cat_spending = []
    for cat in categories:
        if cat.type == TransactionType.expense:
            spent = db.query(func.sum(Transaction.amount)).filter(
                Transaction.user_id == user.id,
                Transaction.category_id == cat.id,
                func.to_char(Transaction.date, 'YYYY-MM') == current_month
            ).scalar() or Decimal("0")
            if spent > 0:
                cat_spending.append({"name": cat.name, "icon": cat.icon, "color": cat.color, "amount": float(spent)})

    cat_spending.sort(key=lambda x: x["amount"], reverse=True)

    return templates.TemplateResponse(request, "dashboard.html", {
        "user": user,
        "transactions": transactions,
        "total_income": float(total_income),
        "total_expense": float(total_expense),
        "balance": float(balance),
        "categories": categories,
        "cat_spending": cat_spending,
        "current_month": now.strftime("%B %Y"),
        "now": now,
    })


# ── TRANSACTIONS PAGE ─────────────────────────────────
@router.get("/transactions", response_class=HTMLResponse)
def transactions_page(
    request: Request,
    type: Optional[str] = None,
    category_id: Optional[str] = None,
    db: Session = Depends(get_db)
):
    try:
        user = get_current_user(request, db)
    except HTTPException:
        return RedirectResponse(url="/auth/login", status_code=302)

    query = db.query(Transaction).filter(Transaction.user_id == user.id)
    if type:
        query = query.filter(Transaction.type == type)
    if category_id:
        query = query.filter(Transaction.category_id == category_id)

    transactions = query.order_by(Transaction.date.desc()).all()
    categories = db.query(Category).filter(Category.user_id == user.id).all()

    return templates.TemplateResponse(request, "transactions.html", {
        "user": user,
        "transactions": transactions,
        "categories": categories,
        "selected_type": type,
        "selected_category": category_id,
    })


# ── ADD TRANSACTION ───────────────────────────────────
@router.post("/transactions/add")
def add_transaction(
    request: Request,
    type: str = Form(...),
    amount: float = Form(...),
    description: str = Form(""),
    category_id: str = Form(""),
    date: str = Form(""),
    db: Session = Depends(get_db)
):
    try:
        user = get_current_user(request, db)
    except HTTPException:
        return RedirectResponse(url="/auth/login", status_code=302)

    date_dt = datetime.now(timezone.utc)
    if date:
        try:
            date_dt = datetime.fromisoformat(date).replace(tzinfo=timezone.utc)
        except ValueError:
            pass

    t = Transaction(
        user_id=user.id,
        type=type,
        amount=Decimal(str(amount)),
        description=description or None,
        category_id=UUID(category_id) if category_id else None,
        date=date_dt,
    )
    db.add(t)
    db.commit()
    return RedirectResponse(url="/transactions", status_code=302)


# ── DELETE TRANSACTION ────────────────────────────────
@router.post("/transactions/{t_id}/delete")
def delete_transaction(t_id: UUID, request: Request, db: Session = Depends(get_db)):
    try:
        user = get_current_user(request, db)
    except HTTPException:
        return RedirectResponse(url="/auth/login", status_code=302)

    t = db.query(Transaction).filter(Transaction.id == t_id, Transaction.user_id == user.id).first()
    if t:
        db.delete(t)
        db.commit()
    return RedirectResponse(url="/transactions", status_code=302)
