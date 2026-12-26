# Twiggy Genie – System Architecture

## 1. Overview

Twiggy Genie follows a simple client-server architecture. The frontend communicates with a FastAPI backend, while the MCP server exposes food-ordering capabilities through MCP tools.

## 2. Architecture Components

### Frontend
- Built using HTML, CSS, and JavaScript.
- Provides a chat interface.
- Displays restaurant information, menus, and cart details.
- Sends API requests to the backend.

### Backend
- Built using Python and FastAPI.
- Handles authentication and user profiles.
- Manages restaurants, dishes, carts, and orders.
- Validates dietary restrictions, allergens, budgets, and order confirmations.

### Database
- Uses SQLite.
- Stores user information, carts, cart items, orders, and confirmation records.

### MCP Server
- Built using FastMCP.
- Communicates with the backend API.
- Exposes eight food-ordering tools.
- Uses bearer-token authentication when accessing protected backend endpoints.

## 3. Request Flow

```text
             USER
               |
               v
       FRONTEND (HTML/CSS/JS)
               |
               v
        FASTAPI BACKEND
               |
        +------+------+
        |             |
        v             v
    SQLITE DB     VALIDATION
        |             |
        +------+------+
               |
               v
        ORDER RESPONSE


       MCP CLIENT
            |
            v
        MCP SERVER
            |
            v
       FASTAPI BACKEND
```

## 4. API Responsibilities

| Endpoint | Purpose |
|---|---|
| GET /restaurants | Search restaurants |
| GET /restaurants/{id}/menu | Retrieve restaurant menu |
| POST /api/eval/token | Create user and authentication token |
| GET /api/profile | Retrieve user profile |
| POST /api/cart/items | Add dishes to cart |
| GET /api/cart | View cart |
| POST /api/orders/preview | Preview an order |
| POST /api/orders/place | Place a confirmed order |
| GET /api/orders/{id} | Track an order |
| POST /api/orders/{id}/cancel | Cancel an order |
| POST /api/orders/{id}/simulate | Simulate order status |

## 5. MCP Tool Responsibilities

- `search_restaurants`: Find restaurants.
- `get_menu`: Retrieve restaurant menus.
- `add_to_cart`: Add dishes to the cart.
- `view_cart`: Display cart contents.
- `preview_order`: Generate an order preview.
- `place_order`: Place an order after confirmation.
- `track_order`: Retrieve order status.
- `cancel_order`: Cancel an order.

## 6. Order Workflow

1. User searches for restaurants.
2. User selects a restaurant and explores its menu.
3. User adds dishes to the cart.
4. Backend validates dietary and allergen restrictions.
5. User requests an order preview.
6. Backend generates a confirmation ID.
7. User confirms the order.
8. Backend validates the confirmation and places the order.
9. User can track or cancel the order.

## 7. Security

- Bearer-token authentication protects user-specific operations.
- Dietary and allergen restrictions are validated by the backend.
- Order placement requires a valid confirmation ID.
- Budget limits are checked before order placement.
- Closed restaurants cannot accept orders.

## 8. Technology Stack

- Python
- FastAPI
- SQLite
- FastMCP
- HTML
- CSS
- JavaScript