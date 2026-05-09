from fastapi import APIRouter, Depends, HTTPException, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timezone
from uuid import UUID
from decimal import Decimal
from app.database import get_db
from app.models import Budget, Category, Transaction, User, TransactionType
from app.auth import decode_token

router = APIRouter(prefix="/budgets", tags=["budgets"])
templates = Jinja2Templates(directory="templates")


def get_current_user(request: Request, db: Session) -> User:
    token = request.cookies.get("access_token")
    if not token:
        raise HTTPException(status_code=401)
    user_id = decode_token(token)
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=401)
    return user


@router.get("", response_class=HTMLResponse)
def budgets_page(request: Request, db: Session = Depends(get_db)):
    try:
        user = get_current_user(request, db)
    except HTTPException:
        return RedirectResponse(url="/auth/login", status_code=302)

    now = datetime.now(timezone.utc)
    current_month = now.strftime("%Y-%m")

    budgets = db.query(Budget).filter(
        Budget.user_id == user.id,
        Budget.month == current_month
    ).all()

    budget_data = []
    for b in budgets:
        spent = db.query(func.sum(Transaction.amount)).filter(
            Transaction.user_id == user.id,
            Transaction.category_id == b.category_id,
            Transaction.type == TransactionType.expense,
            func.to_char(Transaction.date, 'YYYY-MM') == current_month
        ).scalar() or Decimal("0")

        pct = min(float(spent) / float(b.limit_amount) * 100, 100) if b.limit_amount > 0 else 0
        budget_data.append({
            "id": b.id,
            "name": b.name,
            "limit": float(b.limit_amount),
            "spent": float(spent),
            "remaining": float(b.limit_amount) - float(spent),
            "pct": round(pct, 1),
            "color": b.category.color if b.category else "#7c6aff",
            "icon": b.category.icon if b.category else "💰",
            "over": float(spent) > float(b.limit_amount),
        })

    categories = db.query(Category).filter(
        Category.user_id == user.id,
        Category.type == TransactionType.expense
    ).all()

    return templates.TemplateResponse(request, "budgets.html", {
        "user": user,
        "budget_data": budget_data,
        "categories": categories,
        "current_month": now.strftime("%B %Y"),
    })


@router.post("/add")
def add_budget(
    request: Request,
    name: str = Form(...),
    category_id: str = Form(...),
    limit_amount: float = Form(...),
    db: Session = Depends(get_db)
):
    try:
        user = get_current_user(request, db)
    except HTTPException:
        return RedirectResponse(url="/auth/login", status_code=302)

    current_month = datetime.now(timezone.utc).strftime("%Y-%m")
    b = Budget(
        user_id=user.id,
        name=name,
        category_id=UUID(category_id),
        limit_amount=Decimal(str(limit_amount)),
        month=current_month,
    )
    db.add(b)
    db.commit()
    return RedirectResponse(url="/budgets", status_code=302)


@router.post("/{b_id}/delete")
def delete_budget(b_id: UUID, request: Request, db: Session = Depends(get_db)):
    try:
        user = get_current_user(request, db)
    except HTTPException:
        return RedirectResponse(url="/auth/login", status_code=302)

    b = db.query(Budget).filter(Budget.id == b_id, Budget.user_id == user.id).first()
    if b:
        db.delete(b)
        db.commit()
    return RedirectResponse(url="/budgets", status_code=302)
