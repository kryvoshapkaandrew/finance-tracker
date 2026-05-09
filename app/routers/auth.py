from fastapi import APIRouter, Depends, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User, Category, TransactionType
from app.auth import hash_password, verify_password, create_access_token

router = APIRouter(prefix="/auth", tags=["auth"])
templates = Jinja2Templates(directory="templates")

DEFAULT_CATEGORIES = [
    ("🍔", "Food", "expense", "#ff6b6b"),
    ("🚗", "Transport", "expense", "#ffa94d"),
    ("🎮", "Entertainment", "expense", "#a9e34b"),
    ("🏥", "Health", "expense", "#4dabf7"),
    ("🛍️", "Shopping", "expense", "#da77f2"),
    ("🏠", "Housing", "expense", "#ff8787"),
    ("💼", "Salary", "income", "#4ade80"),
    ("📈", "Investment", "income", "#34d399"),
    ("🎁", "Gift", "income", "#60a5fa"),
]


@router.get("/register", response_class=HTMLResponse)
def register_page(request: Request):
    return templates.TemplateResponse(request, "register.html", {})


@router.post("/register")
def register(
    request: Request,
    username: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)
):
    if db.query(User).filter(User.username == username).first():
        return templates.TemplateResponse(request, "register.html", {"error": "Username already taken"})
    if db.query(User).filter(User.email == email).first():
        return templates.TemplateResponse(request, "register.html", {"error": "Email already registered"})

    user = User(username=username, email=email, password_hash=hash_password(password))
    db.add(user)
    db.flush()

    for icon, name, t, color in DEFAULT_CATEGORIES:
        cat = Category(user_id=user.id, name=name, icon=icon, color=color,
                       type=TransactionType.expense if t == "expense" else TransactionType.income)
        db.add(cat)

    db.commit()
    return RedirectResponse(url="/auth/login", status_code=302)


@router.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    return templates.TemplateResponse(request, "login.html", {})


@router.post("/login")
def login(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.username == username).first()
    if not user or not verify_password(password, user.password_hash):
        return templates.TemplateResponse(request, "login.html", {"error": "Invalid credentials"})

    token = create_access_token({"sub": str(user.id)})
    resp = RedirectResponse(url="/", status_code=302)
    resp.set_cookie(key="access_token", value=token, httponly=True)
    return resp


@router.get("/logout")
def logout():
    resp = RedirectResponse(url="/auth/login", status_code=302)
    resp.delete_cookie("access_token")
    return resp
