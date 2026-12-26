import json
from pathlib import Path

# Find the project directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Dataset file paths
RESTAURANTS_FILE = BASE_DIR / "data" / "restaurants.json"
DISHES_FILE = BASE_DIR / "data" / "dishes.json"

# Load restaurant data
with open(RESTAURANTS_FILE, "r", encoding="utf-8") as file:
    restaurants = json.load(file)

# Load dish data
with open(DISHES_FILE, "r", encoding="utf-8") as file:
    dishes = json.load(file)

print("Twiggy Genie Dataset Loaded Successfully!")
print("Restaurants:", len(restaurants))
print("Dishes:", len(dishes))