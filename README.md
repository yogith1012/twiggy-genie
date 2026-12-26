# Twiggy Genie – AI Food Ordering Assistant

## Project Overview

Twiggy Genie is an AI-powered food ordering assistant that helps users discover restaurants, explore menus, manage carts, and place food orders.

The project uses a FastAPI backend, SQLite database, and Model Context Protocol (MCP) server to support secure food-ordering workflows.

## Key Features

- Search restaurants by city, cuisine, rating, and availability.
- Browse restaurant menus and dish details.
- Add dishes to the cart and view cart totals.
- Create order previews before placing orders.
- Require confirmation before placing an order.
- Apply dietary and allergen restrictions.
- Check user budgets and request additional confirmation when required.
- Track and cancel orders.
- Authenticate API requests using bearer tokens.

## Technology Stack

| Component | Technology |
|---|---|
| Backend | Python, FastAPI |
| Database | SQLite |
| MCP Server | FastMCP |
| Frontend | HTML, CSS, JavaScript |
| API Testing | Swagger UI, MCP Inspector |

## Project Structure

```text
twiggy-genie/
├── backend/
│   ├── main.py
│   ├── data_loader.py
│   ├── database.py
│   └── mcp_server.py
├── data/
│   ├── restaurants.json
│   ├── dishes.json
│   ├── intents.json
│   ├── restaurants.csv
│   ├── dishes.csv
│   └── README.md
├── frontend/
│   ├── index.html
│   ├── style.css
│   └── script.js
├── .gitignore
└── README.md
```

## Dataset

The project includes:
- 120 restaurants
- 3,000 dishes
- Restaurant and dish information
- Evaluation intent dataset

## MCP Tools

The MCP server provides eight tools:

1. `search_restaurants`
2. `get_menu`
3. `add_to_cart`
4. `view_cart`
5. `preview_order`
6. `place_order`
7. `track_order`
8. `cancel_order`

## Setup Instructions

### 1. Clone the Repository

```bash
git clone https://github.com/yogith1012/twiggy-genie.git
cd twiggy-genie
```

### 2. Create and Activate Virtual Environment

```bash
py -m venv venv
```

Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

### 3. Install Dependencies

```bash
pip install fastapi uvicorn sqlalchemy python-dotenv "mcp<2" httpx
```

### 4. Start the Backend

```bash
python -m uvicorn backend.main:app --reload
```

Backend URL:

`http://127.0.0.1:8000`

API documentation:

`http://127.0.0.1:8000/docs`

### 5. Start the MCP Server

Open another terminal, activate the virtual environment, and run:

```bash
python -m backend.mcp_server
```

### 6. Open the Frontend

Open `frontend/index.html` in your browser using VS Code Live Server.

## Order Confirmation

Twiggy Genie follows a confirmation-based ordering workflow:

1. Search for restaurants.
2. Browse available dishes.
3. Add dishes to the cart.
4. Preview the order.
5. Confirm the order.
6. Track or cancel the order.

The backend validates the confirmation before accepting an order.

## Security and Validation

- Bearer-token authentication.
- Dietary restriction checks.
- Allergen validation.
- Budget validation.
- Order confirmation validation.
- Closed restaurant order prevention.

## GitHub Repository

[https://github.com/yogith1012/twiggy-genie](https://github.com/yogith1012/twiggy-genie)

## Project Goal

To demonstrate how AI assistants, MCP tools, and backend APIs can work together to create a practical food-ordering experience.