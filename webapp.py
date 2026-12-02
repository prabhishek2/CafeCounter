"""FastAPI backend and static frontend for the billing project."""

from contextlib import asynccontextmanager
from decimal import Decimal, ROUND_HALF_UP
import hmac
import os
import secrets
import time
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from config import load_local_env
from database import connection

load_local_env()

WEB_DIR = Path(__file__).parent / "web"
ADMIN_PASSWORD = os.environ.get("BILLING_ADMIN_PASSWORD", "")
SESSION_LIFETIME = 8 * 60 * 60
POINTS_PER_RUPEES = 100
TAX_RATE = Decimal("0.12")
SESSIONS = {}


@asynccontextmanager
async def lifespan(_app):
    if not ADMIN_PASSWORD:
        raise RuntimeError(
            "Add BILLING_ADMIN_PASSWORD to the local .env file before starting the server."
        )
    yield


app = FastAPI(title="Restaurant Billing & Loyalty API", version="1.0.0", lifespan=lifespan)
app.mount("/assets", StaticFiles(directory=WEB_DIR), name="assets")


class LoginRequest(BaseModel):
    password: str


class MenuItemRequest(BaseModel):
    item_name: str = Field(min_length=1, max_length=100)
    price: Decimal = Field(gt=0)


class MenuPriceRequest(BaseModel):
    price: Decimal = Field(gt=0)


class CheckoutLine(BaseModel):
    item_name: str = Field(min_length=1, max_length=100)
    quantity: int = Field(ge=1, le=999)


class CheckoutRequest(BaseModel):
    phone: str = Field(min_length=1, max_length=20)
    items: list[CheckoutLine] = Field(min_length=1)


def money(value):
    return float(Decimal(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def admin_session_valid(request: Request):
    token = request.cookies.get("billing_admin")
    expires = SESSIONS.get(token)
    if not expires:
        return False
    if expires < time.time():
        SESSIONS.pop(token, None)
        return False
    return True


def require_admin(request: Request):
    if not admin_session_valid(request):
        raise HTTPException(status_code=401, detail="Admin sign-in required.")


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(WEB_DIR / "index.html")


@app.get("/api/session")
def get_session(request: Request):
    return {"authenticated": admin_session_valid(request)}


@app.post("/api/login")
def login(data: LoginRequest, response: Response):
    if not hmac.compare_digest(data.password, ADMIN_PASSWORD):
        raise HTTPException(status_code=401, detail="Incorrect admin password.")
    token = secrets.token_urlsafe(32)
    SESSIONS[token] = time.time() + SESSION_LIFETIME
    response.set_cookie(
        key="billing_admin",
        value=token,
        max_age=SESSION_LIFETIME,
        httponly=True,
        samesite="strict",
        path="/",
    )
    return {"ok": True}


@app.post("/api/logout")
def logout(request: Request, response: Response):
    token = request.cookies.get("billing_admin")
    if token:
        SESSIONS.pop(token, None)
    response.delete_cookie("billing_admin", path="/")
    return {"ok": True}


@app.get("/api/menu")
def menu_list():
    conn = connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT item_name, price FROM menu ORDER BY item_name")
        return [{"item_name": name, "price": money(price)} for name, price in cursor.fetchall()]
    finally:
        cursor.close()
        conn.close()


@app.post("/api/menu", status_code=201, dependencies=[Depends(require_admin)])
def menu_add(data: MenuItemRequest):
    item_name = data.item_name.strip()
    if not item_name:
        raise HTTPException(status_code=422, detail="Enter an item name.")
    conn = connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT 1 FROM menu WHERE LOWER(item_name) = LOWER(%s)", (item_name,))
        if cursor.fetchone():
            raise HTTPException(status_code=409, detail="That menu item already exists.")
        cursor.execute("INSERT INTO menu (item_name, price) VALUES (%s, %s)", (item_name, data.price))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()
    return {"ok": True}


@app.put("/api/menu/{item_name}", dependencies=[Depends(require_admin)])
def menu_update(item_name: str, data: MenuPriceRequest):
    conn = connection()
    cursor = conn.cursor()
    try:
        cursor.execute("UPDATE menu SET price = %s WHERE item_name = %s", (data.price, item_name))
        changed = cursor.rowcount
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()
    if not changed:
        raise HTTPException(status_code=404, detail="Menu item not found.")
    return {"ok": True}


@app.delete("/api/menu/{item_name}", dependencies=[Depends(require_admin)])
def menu_delete(item_name: str):
    conn = connection()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM menu WHERE item_name = %s", (item_name,))
        changed = cursor.rowcount
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()
    if not changed:
        raise HTTPException(status_code=404, detail="Menu item not found.")
    return {"ok": True}


@app.get("/api/customers", dependencies=[Depends(require_admin)])
def customer_list():
    conn = connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT phone, points FROM customers ORDER BY phone")
        return [{"phone": phone, "points": points} for phone, points in cursor.fetchall()]
    finally:
        cursor.close()
        conn.close()


@app.post("/api/checkout", status_code=201)
def checkout(data: CheckoutRequest):
    phone = data.phone.strip()
    if not phone:
        raise HTTPException(status_code=422, detail="Enter a customer phone number.")

    conn = connection()
    cursor = conn.cursor()
    try:
        lines = []
        subtotal = Decimal("0")
        for entry in data.items:
            cursor.execute("SELECT price FROM menu WHERE item_name = %s", (entry.item_name,))
            row = cursor.fetchone()
            if row is None:
                raise HTTPException(status_code=404, detail=f"Menu item no longer exists: {entry.item_name}")
            price = Decimal(row[0])
            line_total = price * entry.quantity
            subtotal += line_total
            lines.append({
                "item_name": entry.item_name,
                "quantity": entry.quantity,
                "price": money(price),
                "total": money(line_total),
            })

        tax = (subtotal * TAX_RATE).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        total = subtotal + tax
        points = int(total // POINTS_PER_RUPEES)
        cursor.execute(
            """INSERT INTO customers (phone, points) VALUES (%s, %s)
               ON CONFLICT (phone) DO UPDATE
               SET points = customers.points + EXCLUDED.points""",
            (phone, points),
        )
        conn.commit()
        cursor.execute("SELECT points FROM customers WHERE phone = %s", (phone,))
        total_points = cursor.fetchone()[0]
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()

    return {
        "phone": phone,
        "items": lines,
        "subtotal": money(subtotal),
        "tax": money(tax),
        "total": money(total),
        "points_earned": points,
        "total_points": total_points,
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("webapp:app", host="127.0.0.1", port=8000, reload=False)
