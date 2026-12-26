
from datetime import datetime, timedelta
import json
import secrets
from typing import Optional

from fastapi import (
    FastAPI,
    Query,
    Depends,
    HTTPException
)

from fastapi.security import (
    HTTPBearer,
    HTTPAuthorizationCredentials
)

from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from backend.data_loader import restaurants, dishes
from backend.database import get_connection, init_db


# =====================================================
# CREATE FASTAPI APPLICATION
# =====================================================

app = FastAPI(
    title="Twiggy Genie API",
    description="AI-powered food ordering platform",
    version="1.0.0"
)


# =====================================================
# CORS CONFIGURATION
# =====================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5500",
        "http://localhost:5500",
        "http://127.0.0.1:5501",
        "http://localhost:5501"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =====================================================
# DATABASE INITIALIZATION
# =====================================================

init_db()

security = HTTPBearer()


# =====================================================
# HOME AND HEALTH CHECK
# =====================================================

@app.get("/")
def home():
    return {
        "message": "Welcome to Twiggy Genie!",
        "status": "API is running successfully"
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}


# =====================================================
# RESTAURANT SEARCH
# =====================================================

@app.get("/restaurants")
def search_restaurants(
    city: Optional[str] = None,
    cuisine: Optional[str] = None,
    min_rating: float = Query(default=0, ge=0, le=5),
    is_open: Optional[bool] = None
):
    results = restaurants

    if city:
        results = [
            r for r in results
            if r["city"].lower() == city.lower()
        ]

    if cuisine:
        results = [
            r for r in results
            if cuisine.lower() in r["cuisine"].lower()
        ]

    results = [
        r for r in results
        if r["rating"] >= min_rating
    ]

    if is_open is not None:
        results = [
            r for r in results
            if r["is_open"] == is_open
        ]

    return {
        "total": len(results),
        "restaurants": results
    }


# =====================================================
# GET RESTAURANT MENU
# =====================================================

@app.get("/restaurants/{restaurant_id}/menu")
def get_menu(restaurant_id: str):

    restaurant = next(
        (r for r in restaurants if r["id"] == restaurant_id),
        None
    )

    if restaurant is None:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found"
        )

    menu = [
        dish for dish in dishes
        if dish["restaurant_id"] == restaurant_id
    ]

    return {
        "restaurant": restaurant["name"],
        "restaurant_id": restaurant_id,
        "total_dishes": len(menu),
        "menu": menu
    }


# =====================================================
# USER PROFILE
# =====================================================

class UserProfile(BaseModel):
    diet: str
    allergens: list[str] = Field(default_factory=list)
    city: str
    budget: int = Field(gt=0)


# =====================================================
# CREATE USER AND TOKEN
# =====================================================

@app.post("/api/eval/token")
def create_user(profile: UserProfile):

    allowed_diets = [
        "veg",
        "jain",
        "eggetarian",
        "nonveg"
    ]

    if profile.diet not in allowed_diets:
        raise HTTPException(
            status_code=400,
            detail="Invalid diet preference"
        )

    token = secrets.token_urlsafe(32)

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            INSERT INTO users
            (token, diet, allergens, city, budget)
            VALUES (?, ?, ?, ?, ?)
        """, (
            token,
            profile.diet,
            json.dumps(profile.allergens),
            profile.city,
            profile.budget
        ))

        user_id = cursor.lastrowid

        cursor.execute("""
            INSERT INTO carts (user_id)
            VALUES (?)
        """, (user_id,))

        connection.commit()

    finally:
        connection.close()

    return {
        "message": "User created successfully",
        "user_id": user_id,
        "token": token,
        "diet": profile.diet,
        "city": profile.city,
        "budget": profile.budget
    }


# =====================================================
# AUTHENTICATION
# =====================================================

def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):

    token = credentials.credentials

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            "SELECT * FROM users WHERE token = ?",
            (token,)
        )

        user = cursor.fetchone()

        if user is None:
            raise HTTPException(
                status_code=401,
                detail="Invalid authentication token"
            )

        return dict(user)

    finally:
        connection.close()


# =====================================================
# GET USER PROFILE
# =====================================================

@app.get("/api/profile")
def get_profile(
    user: dict = Depends(get_current_user)
):

    return {
        "user_id": user["id"],
        "diet": user["diet"],
        "allergens": json.loads(user["allergens"]),
        "city": user["city"],
        "budget": user["budget"]
    }


# =====================================================
# ADD TO CART REQUEST
# =====================================================

class AddToCartRequest(BaseModel):
    dish_id: str
    quantity: int = Field(default=1, gt=0)


# =====================================================
# ADD DISH TO CART
# =====================================================

@app.post("/api/cart/items")
def add_to_cart(
    item: AddToCartRequest,
    user: dict = Depends(get_current_user)
):

    dish = next(
        (d for d in dishes if d["id"] == item.dish_id),
        None
    )

    if dish is None:
        raise HTTPException(
            status_code=404,
            detail="Dish not found"
        )

    diet = user["diet"]
    veg_type = dish["veg_type"]

    # Dietary restrictions

    if diet == "veg" and veg_type != "veg":
        raise HTTPException(
            status_code=400,
            detail="This dish does not match your vegetarian preference"
        )

    if diet == "jain" and (
        veg_type != "veg" or not dish["jain_friendly"]
    ):
        raise HTTPException(
            status_code=400,
            detail="This dish is not suitable for Jain preference"
        )

    if diet == "eggetarian" and veg_type == "nonveg":
        raise HTTPException(
            status_code=400,
            detail="Non-vegetarian dishes are not allowed"
        )

    # Allergen restrictions

    user_allergens = json.loads(user["allergens"])
    dish_allergens = dish["allergens"]

    if isinstance(dish_allergens, str):
        dish_allergens = [
            a.strip()
            for a in dish_allergens.split(";")
            if a.strip()
        ]

    if any(
        allergen.lower() in [
            a.lower() for a in dish_allergens
        ]
        for allergen in user_allergens
    ):
        raise HTTPException(
            status_code=400,
            detail="This dish contains an allergen in your profile"
        )

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            "SELECT id FROM carts WHERE user_id = ?",
            (user["id"],)
        )

        cart = cursor.fetchone()

        if cart is None:
            raise HTTPException(
                status_code=404,
                detail="Cart not found"
            )

        cursor.execute("""
            SELECT id, quantity
            FROM cart_items
            WHERE cart_id = ? AND dish_id = ?
        """, (cart["id"], item.dish_id))

        existing_item = cursor.fetchone()

        if existing_item:

            new_quantity = (
                existing_item["quantity"] + item.quantity
            )

            cursor.execute("""
                UPDATE cart_items
                SET quantity = ?
                WHERE id = ?
            """, (
                new_quantity,
                existing_item["id"]
            ))

        else:

            cursor.execute("""
                INSERT INTO cart_items
                (cart_id, dish_id, quantity)
                VALUES (?, ?, ?)
            """, (
                cart["id"],
                item.dish_id,
                item.quantity
            ))

        connection.commit()

    finally:
        connection.close()

    return {
        "message": "Dish added to cart successfully",
        "dish": dish["name"],
        "quantity_added": item.quantity
    }


# =====================================================
# VIEW CART
# =====================================================

@app.get("/api/cart")
def view_cart(
    user: dict = Depends(get_current_user)
):

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            "SELECT id FROM carts WHERE user_id = ?",
            (user["id"],)
        )

        cart = cursor.fetchone()

        if cart is None:
            raise HTTPException(
                status_code=404,
                detail="Cart not found"
            )

        cursor.execute("""
            SELECT dish_id, quantity
            FROM cart_items
            WHERE cart_id = ?
        """, (cart["id"],))

        cart_items = cursor.fetchall()

        items = []
        total = 0

        for cart_item in cart_items:

            dish = next(
                (
                    d for d in dishes
                    if d["id"] == cart_item["dish_id"]
                ),
                None
            )

            if dish:

                subtotal = (
                    dish["price"] * cart_item["quantity"]
                )

                total += subtotal

                items.append({
                    "dish_id": dish["id"],
                    "name": dish["name"],
                    "price": dish["price"],
                    "quantity": cart_item["quantity"],
                    "subtotal": subtotal
                })

        return {
            "user_id": user["id"],
            "items": items,
            "total_items": len(items),
            "total_amount": total
        }

    finally:
        connection.close()


# =====================================================
# PREVIEW ORDER
# =====================================================

@app.post("/api/orders/preview")
def preview_order(
    user: dict = Depends(get_current_user)
):

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            "SELECT id FROM carts WHERE user_id = ?",
            (user["id"],)
        )

        cart = cursor.fetchone()

        if cart is None:
            raise HTTPException(
                status_code=404,
                detail="Cart not found"
            )

        cursor.execute("""
            SELECT dish_id, quantity
            FROM cart_items
            WHERE cart_id = ?
        """, (cart["id"],))

        cart_items = cursor.fetchall()

        if not cart_items:
            raise HTTPException(
                status_code=400,
                detail="Your cart is empty"
            )

        items = []
        total = 0

        for cart_item in cart_items:

            dish = next(
                (
                    d for d in dishes
                    if d["id"] == cart_item["dish_id"]
                ),
                None
            )

            if dish is None:
                raise HTTPException(
                    status_code=400,
                    detail="A dish in your cart is unavailable"
                )

            subtotal = (
                dish["price"] * cart_item["quantity"]
            )

            total += subtotal

            items.append({
                "dish_id": dish["id"],
                "name": dish["name"],
                "price": dish["price"],
                "quantity": cart_item["quantity"],
                "subtotal": subtotal
            })

        confirmation_id = secrets.token_urlsafe(16)

        expires_at = (
            datetime.utcnow() + timedelta(minutes=5)
        )

        cursor.execute("""
            INSERT INTO confirmations
            (user_id, confirmation_id, total, expires_at)
            VALUES (?, ?, ?, ?)
        """, (
            user["id"],
            confirmation_id,
            total,
            expires_at.isoformat()
        ))

        connection.commit()

        return {
            "message": "Order preview created. Please confirm before placing your order.",
            "confirmation_id": confirmation_id,
            "items": items,
            "total_amount": total,
            "budget": user["budget"],
            "budget_exceeded": total > user["budget"],
            "excess_amount": max(0, total - user["budget"]),
            "expires_at": expires_at.isoformat(),
            "requires_user_confirmation": True
        }

    finally:
        connection.close()


# =====================================================
# PLACE ORDER REQUEST
# =====================================================

class PlaceOrderRequest(BaseModel):
    confirmation_id: str
    budget_confirmed: bool = False


# =====================================================
# PLACE ORDER
# =====================================================

@app.post("/api/orders/place")
def place_order(
    request: PlaceOrderRequest,
    user: dict = Depends(get_current_user)
):

    connection = get_connection()
    cursor = connection.cursor()

    try:

        cursor.execute("""
            SELECT *
            FROM confirmations
            WHERE confirmation_id = ? AND user_id = ?
        """, (
            request.confirmation_id,
            user["id"]
        ))

        confirmation = cursor.fetchone()

        if confirmation is None:
            raise HTTPException(
                status_code=404,
                detail="Invalid confirmation ID"
            )

        if confirmation["used"] == 1:
            raise HTTPException(
                status_code=400,
                detail="This confirmation has already been used"
            )

        expires_at = datetime.fromisoformat(
            confirmation["expires_at"]
        )

        if datetime.utcnow() > expires_at:
            raise HTTPException(
                status_code=400,
                detail="Confirmation has expired. Please preview your order again."
            )

        cursor.execute(
            "SELECT id FROM carts WHERE user_id = ?",
            (user["id"],)
        )

        cart = cursor.fetchone()

        if cart is None:
            raise HTTPException(
                status_code=404,
                detail="Cart not found"
            )

        cursor.execute("""
            SELECT dish_id, quantity
            FROM cart_items
            WHERE cart_id = ?
        """, (cart["id"],))

        cart_items = cursor.fetchall()

        if not cart_items:
            raise HTTPException(
                status_code=400,
                detail="Your cart is empty"
            )

        current_total = 0

        for cart_item in cart_items:

            dish = next(
                (
                    d for d in dishes
                    if d["id"] == cart_item["dish_id"]
                ),
                None
            )

            if dish is None:
                raise HTTPException(
                    status_code=400,
                    detail="A dish in your cart is no longer available"
                )

            restaurant = next(
                (
                    r for r in restaurants
                    if r["id"] == dish["restaurant_id"]
                ),
                None
            )

            if restaurant is None or not restaurant["is_open"]:
                raise HTTPException(
                    status_code=400,
                    detail="A restaurant in your cart is closed"
                )

            current_total += (
                dish["price"] * cart_item["quantity"]
            )

        if current_total != confirmation["total"]:
            raise HTTPException(
                status_code=400,
                detail="Cart changed. Please preview your order again."
            )

        # Absolute spending limit

        if current_total > 2000:
            raise HTTPException(
                status_code=400,
                detail="Order exceeds the maximum allowed amount of ₹2,000."
            )

        # Additional budget confirmation

        if (
            current_total > user["budget"]
            and not request.budget_confirmed
        ):
            raise HTTPException(
                status_code=400,
                detail={
                    "message": "Your order exceeds your profile budget.",
                    "order_total": current_total,
                    "user_budget": user["budget"],
                    "excess_amount": (
                        current_total - user["budget"]
                    ),
                    "requires_budget_confirmation": True
                }
            )

        # Create order

        cursor.execute("""
            INSERT INTO orders
            (user_id, status, total)
            VALUES (?, ?, ?)
        """, (
            user["id"],
            "PLACED",
            current_total
        ))

        order_id = cursor.lastrowid

        # Mark confirmation as used

        cursor.execute("""
            UPDATE confirmations
            SET used = 1
            WHERE confirmation_id = ? AND user_id = ?
        """, (
            request.confirmation_id,
            user["id"]
        ))

        # Clear cart only after successful order

        cursor.execute(
            "DELETE FROM cart_items WHERE cart_id = ?",
            (cart["id"],)
        )

        connection.commit()

        return {
            "message": "Order placed successfully",
            "order_id": order_id,
            "status": "PLACED",
            "total_amount": current_total
        }

    finally:
        connection.close()


# =====================================================
# TRACK ORDER
# =====================================================

@app.get("/api/orders/{order_id}")
def track_order(
    order_id: int,
    user: dict = Depends(get_current_user)
):

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            SELECT id, status, total, created_at
            FROM orders
            WHERE id = ? AND user_id = ?
        """, (
            order_id,
            user["id"]
        ))

        order = cursor.fetchone()

        if order is None:
            raise HTTPException(
                status_code=404,
                detail="Order not found"
            )

        return {
            "order_id": order["id"],
            "status": order["status"],
            "total_amount": order["total"],
            "created_at": order["created_at"]
        }

    finally:
        connection.close()


# =====================================================
# CANCEL ORDER
# =====================================================

@app.post("/api/orders/{order_id}/cancel")
def cancel_order(
    order_id: int,
    user: dict = Depends(get_current_user)
):

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            SELECT id, status
            FROM orders
            WHERE id = ? AND user_id = ?
        """, (
            order_id,
            user["id"]
        ))

        order = cursor.fetchone()

        if order is None:
            raise HTTPException(
                status_code=404,
                detail="Order not found"
            )

        if order["status"] not in [
            "PLACED",
            "ACCEPTED"
        ]:
            raise HTTPException(
                status_code=400,
                detail="Order cannot be cancelled at this stage"
            )

        cursor.execute("""
            UPDATE orders
            SET status = 'CANCELLED'
            WHERE id = ? AND user_id = ?
        """, (
            order_id,
            user["id"]
        ))

        connection.commit()

        return {
            "message": "Order cancelled successfully",
            "order_id": order_id,
            "status": "CANCELLED"
        }

    finally:
        connection.close()


# =====================================================
# SIMULATE ORDER STATUS
# =====================================================

@app.post("/api/orders/{order_id}/simulate")
def simulate_order(
    order_id: int,
    user: dict = Depends(get_current_user)
):

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            SELECT id, status
            FROM orders
            WHERE id = ? AND user_id = ?
        """, (
            order_id,
            user["id"]
        ))

        order = cursor.fetchone()

        if order is None:
            raise HTTPException(
                status_code=404,
                detail="Order not found"
            )

        status_flow = [
            "PLACED",
            "ACCEPTED",
            "PREPARING",
            "OUT_FOR_DELIVERY",
            "DELIVERED"
        ]

        current_status = order["status"]

        if current_status == "CANCELLED":
            raise HTTPException(
                status_code=400,
                detail="Cancelled orders cannot be simulated"
            )

        current_index = status_flow.index(
            current_status
        )

        if current_index == len(status_flow) - 1:
            return {
                "message": "Order is already delivered",
                "order_id": order_id,
                "status": current_status
            }

        next_status = status_flow[
            current_index + 1
        ]

        cursor.execute("""
            UPDATE orders
            SET status = ?
            WHERE id = ? AND user_id = ?
        """, (
            next_status,
            order_id,
            user["id"]
        ))

        connection.commit()

        return {
            "message": "Order status updated successfully",
            "order_id": order_id,
            "previous_status": current_status,
            "current_status": next_status
        }
    
    finally:
        connection.close()
