import httpx
from mcp.server.fastmcp import FastMCP, Context

from backend.data_loader import restaurants, dishes

# Create MCP server
mcp = FastMCP("Twiggy Genie")

# FastAPI backend address
API_URL = "http://127.0.0.1:8000"

# MCP server port
mcp.settings.host = "127.0.0.1"
mcp.settings.port = 8001


# Get authenticated user's token from MCP request
def get_headers(ctx: Context):
    request = ctx.request_context.request
    authorization = request.headers.get("authorization")

    if not authorization or not authorization.startswith("Bearer "):
        raise ValueError("Authentication required. Provide a Bearer token.")

    return {"Authorization": authorization}


# 1. Search restaurants
@mcp.tool()
def search_restaurants(
    city: str,
    cuisine: str = "",
    min_rating: float = 0
):
    """Search restaurants by city, cuisine and rating."""

    results = []

    for restaurant in restaurants:
        if restaurant["city"].lower() != city.lower():
            continue

        if cuisine and cuisine.lower() not in restaurant["cuisine"].lower():
            continue

        if restaurant["rating"] < min_rating:
            continue

        results.append({
            "id": restaurant["id"],
            "name": restaurant["name"],
            "city": restaurant["city"],
            "cuisine": restaurant["cuisine"],
            "rating": restaurant["rating"],
            "is_open": restaurant["is_open"]
        })

    return results


# 2. Get restaurant menu
@mcp.tool()
def get_menu(restaurant_id: str):
    """Get dishes available at a restaurant."""

    restaurant = next(
        (r for r in restaurants if r["id"] == restaurant_id),
        None
    )

    if restaurant is None:
        return {"error": "Restaurant not found"}

    menu = [
        dish for dish in dishes
        if dish["restaurant_id"] == restaurant_id
    ]

    return {
        "restaurant": restaurant["name"],
        "restaurant_id": restaurant_id,
        "menu": menu
    }


# 3. Add dish to cart
@mcp.tool()
async def add_to_cart(
    dish_id: str,
    quantity: int = 1,
    ctx: Context = None
):
    """Add a dish to the authenticated user's cart."""

    headers = get_headers(ctx)

    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{API_URL}/api/cart/items",
            json={"dish_id": dish_id, "quantity": quantity},
            headers=headers
        )

    return response.json()


# 4. View cart
@mcp.tool()
async def view_cart(ctx: Context):
    """View the authenticated user's shopping cart."""

    headers = get_headers(ctx)

    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"{API_URL}/api/cart",
            headers=headers
        )

    return response.json()


# 5. Preview order
@mcp.tool()
async def preview_order(ctx: Context):
    """Preview cart and generate an order confirmation ID."""

    headers = get_headers(ctx)

    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{API_URL}/api/orders/preview",
            headers=headers
        )

    return response.json()


# 6. Place order
@mcp.tool()
async def place_order(
    confirmation_id: str,
    budget_confirmed: bool = False,
    ctx: Context = None
):
    """Place an order after user confirmation.
    Requires additional confirmation if the order exceeds the user's budget.
    """
    headers = get_headers(ctx)

    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{API_URL}/api/orders/place",
            json={
                "confirmation_id": confirmation_id,
                "budget_confirmed": budget_confirmed
            },
            headers=headers
        )

    return response.json()


# 7. Track order
@mcp.tool()
async def track_order(
    order_id: int,
    ctx: Context
):
    """Track the status of an order."""

    headers = get_headers(ctx)

    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"{API_URL}/api/orders/{order_id}",
            headers=headers
        )

    return response.json()


# 8. Cancel order
@mcp.tool()
async def cancel_order(
    order_id: int,
    ctx: Context
):
    """Cancel an eligible order."""

    headers = get_headers(ctx)

    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{API_URL}/api/orders/{order_id}/cancel",
            headers=headers
        )

    return response.json()


# Start MCP server
if __name__ == "__main__":
    mcp.run(transport="streamable-http")