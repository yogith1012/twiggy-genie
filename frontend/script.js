
const API_URL = "https://twiggy-genie-2bbx.onrender.com";
let authToken = localStorage.getItem("twiggy_token");
let confirmationId = sessionStorage.getItem("twiggy_confirmation_id");
let isProcessing = false;

// HTML elements
const chatBox = document.getElementById("chatBox");
const userInput = document.getElementById("userInput");
const sendBtn = document.getElementById("sendBtn");
const cartItems = document.getElementById("cartItems");
const cartTotal = document.getElementById("cartTotal");

const profileFormElement = document.getElementById("profileForm");
const profileSection = document.getElementById("profileSection");
const mainContainer = document.getElementById("mainContainer");

console.log("Twiggy Genie JavaScript Loaded");

// Display messages
function addMessage(message, type = "bot") {
    if (!chatBox) return;

    const div = document.createElement("div");

    div.className = `message ${type}`;
    div.textContent = message;

    div.style.setProperty("display", "block", "important");
    div.style.setProperty("opacity", "1", "important");
    div.style.setProperty("visibility", "visible", "important");
    div.style.setProperty("animation", "none", "important");
    div.style.setProperty("transition", "none", "important");

    chatBox.appendChild(div);
    chatBox.scrollTop = chatBox.scrollHeight;
}

// API request
async function apiRequest(endpoint, options = {}) {
    console.log("API REQUEST:", endpoint);

    const response = await fetch(`${API_URL}${endpoint}`, {
        ...options,
        headers: {
            "Content-Type": "application/json",
            ...(authToken
                ? { Authorization: `Bearer ${authToken}` }
                : {}),
            ...options.headers
        }
    });

    const data = await response.json();

    console.log("API RESPONSE:", data);

    if (!response.ok) {
        throw new Error(
            typeof data.detail === "string"
                ? data.detail
                : JSON.stringify(data.detail || data)
        );
    }

    return data;
}

// Initialize user
async function initializeUser(profile) {
    const allergens = profile.allergies
        ? profile.allergies
            .split(",")
            .map(item => item.trim())
            .filter(Boolean)
        : [];

    const data = await apiRequest("/api/eval/token", {
        method: "POST",
        body: JSON.stringify({
            diet: profile.diet,
            allergens: allergens,
            city: profile.city,
            budget: profile.budget
        })
    });

    if (!data.token) {
        throw new Error("Backend did not return an authentication token.");
    }

    authToken = data.token;

    localStorage.setItem("twiggy_token", authToken);
    localStorage.setItem("twiggy_profile", JSON.stringify(profile));

    return data;
}

// Profile form submission
if (profileFormElement) {
    profileFormElement.addEventListener("submit", async function(event) {
        event.preventDefault();

        if (isProcessing) return;

        const userProfile = {
            name: document.getElementById("fullName").value.trim(),
            city: document.getElementById("city").value.trim(),
            address: document.getElementById("address").value.trim(),
            diet: document.getElementById("diet").value,
            allergies: document.getElementById("allergies").value.trim(),
            budget: Number(document.getElementById("budget").value)
        };

        if (
            !userProfile.name ||
            !userProfile.city ||
            !userProfile.address ||
            !userProfile.diet ||
            !userProfile.budget
        ) {
            alert("Please fill in all required fields.");
            return;
        }

        isProcessing = true;

        try {
            await initializeUser(userProfile);

            if (profileSection) profileSection.hidden = true;
            if (mainContainer) mainContainer.hidden = false;

            addMessage(
                `Hello ${userProfile.name}! Welcome to Twiggy Genie.\n\nYour profile is ready. What would you like to eat today?`
            );

            await refreshCart();

        } catch (error) {
            alert("Profile registration failed: " + error.message);
            console.error(error);

        } finally {
            isProcessing = false;
        }
    });
}

// Search restaurants
async function searchRestaurants(city) {
    try {
        const data = await apiRequest(
            `/restaurants?city=${encodeURIComponent(city)}`
        );

        if (!data.restaurants || data.restaurants.length === 0) {
            addMessage(`No restaurants found in ${city}.`);
            return;
        }

        addMessage(`Found ${data.total} restaurants in ${city}:`);

        data.restaurants.slice(0, 8).forEach(restaurant => {
            addMessage(
                `${restaurant.name} | ${restaurant.cuisine} | Rating: ${restaurant.rating} | ${restaurant.is_open ? "Open" : "Closed"} | ID: ${restaurant.id}`
            );
        });

    } catch (error) {
        addMessage(error.message);
        console.error("Restaurant Error:", error);
    }
}

// Get menu
async function getMenu(restaurantId) {
    try {
        const data = await apiRequest(
            `/restaurants/${restaurantId}/menu`
        );

        addMessage(`Menu for ${data.restaurant}:`);

        data.menu.slice(0, 15).forEach(dish => {
            addMessage(
                `${dish.name} | ₹${dish.price} | ID: ${dish.id}`
            );
        });

    } catch (error) {
        addMessage(error.message);
        console.error("Menu Error:", error);
    }
}

// Add dish
async function addDish(dishId, quantity = 1) {
    try {
        const data = await apiRequest("/api/cart/items", {
            method: "POST",
            body: JSON.stringify({
                dish_id: dishId,
                quantity: quantity
            })
        });

        addMessage(data.message || "Dish added successfully!");

        await refreshCart();

    } catch (error) {
        addMessage(error.message);
        console.error("Add Dish Error:", error);
    }
}

// Refresh cart
async function refreshCart() {
    try {
        const data = await apiRequest("/api/cart");

        if (!cartItems || !cartTotal) return;

        cartItems.replaceChildren();

        if (!data.items || data.items.length === 0) {
            cartItems.textContent = "Your cart is empty.";
        } else {
            data.items.forEach(item => {
                const div = document.createElement("p");

                div.textContent =
                    `${item.name} × ${item.quantity} - ₹${item.subtotal}`;

                div.style.marginBottom = "12px";

                cartItems.appendChild(div);
            });
        }

        cartTotal.textContent = data.total_amount || 0;

    } catch (error) {
        console.error("Cart Error:", error);
    }
}

// Preview order
async function previewOrder() {
    console.log("CHECKOUT FUNCTION STARTED");

    try {
        const data = await apiRequest("/api/orders/preview", {
            method: "POST"
        });

        if (!data.confirmation_id) {
            addMessage(
                data.message || "Could not create order preview."
            );
            return;
        }

        confirmationId = data.confirmation_id;

        sessionStorage.setItem(
            "twiggy_confirmation_id",
            confirmationId
        );

        // Reset previous budget confirmation
        sessionStorage.removeItem("twiggy_budget_confirmation_pending");

        let previewMessage =
            `ORDER PREVIEW\n\n` +
            `Total Amount: ₹${data.total_amount}\n`;

        if (data.budget !== undefined) {
            previewMessage += `Your Budget: ₹${data.budget}\n`;
        }

        previewMessage +=
            `\n${data.message}\n\n` +
            `Please reply YES to confirm your order or NO to cancel.`;

        addMessage(previewMessage);

        console.log("Confirmation ID saved.");

    } catch (error) {
        addMessage("Checkout failed: " + error.message);
        console.error("Preview Error:", error);
    }
}

// Place order
async function placeOrder() {
    if (!confirmationId) {
        addMessage(
            "No active order confirmation found. Please checkout again."
        );
        return;
    }

    const budgetConfirmed =
        sessionStorage.getItem("twiggy_budget_confirmation_pending") === "true";

    try {
        const response = await fetch(`${API_URL}/api/orders/place`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "Authorization": `Bearer ${authToken}`
            },
            body: JSON.stringify({
                confirmation_id: confirmationId,
                budget_confirmed: budgetConfirmed
            })
        });

        const data = await response.json();

        console.log("PLACE ORDER RESPONSE:", data);

        if (!response.ok) {
            const detail = data.detail;

            if (
                detail &&
                typeof detail === "object" &&
                detail.requires_budget_confirmation
            ) {
                sessionStorage.setItem(
                    "twiggy_budget_confirmation_pending",
                    "true"
                );

                addMessage(
                    `⚠️ Budget Alert!\n\n` +
                    `Your order total is ₹${detail.total}.\n` +
                    `Your budget is ₹${detail.budget}.\n` +
                    `Amount exceeding budget: ₹${detail.excess_amount}.\n\n` +
                    `Type YES again to approve this order, or NO to cancel.`
                );

                return;
            }

            const errorMessage =
                typeof detail === "string"
                    ? detail
                    : JSON.stringify(detail || data);

            addMessage("Unable to place your order: " + errorMessage);
            return;
        }

        // Order successful
        sessionStorage.removeItem("twiggy_budget_confirmation_pending");
        sessionStorage.removeItem("twiggy_confirmation_id");

        confirmationId = null;

        addMessage(
            `🎉 Order placed successfully!\n\n` +
            `Order ID: ${data.order_id}\n` +
            `Status: ${data.status}\n` +
            `Total Amount: ₹${data.total ?? data.total_amount ?? "N/A"}`
        );

        await refreshCart();

    } catch (error) {
        addMessage("Error placing order: " + error.message);
        console.error("Place Order Error:", error);
    }
}

// Handle chat messages
async function handleMessage() {
    if (isProcessing) return;

    const message = userInput.value.trim();

    if (!message) return;

    if (!authToken) {
        addMessage("Please complete your profile first.");
        return;
    }

    isProcessing = true;

    addMessage(message, "user");

    userInput.value = "";

    const text = message.toLowerCase();

    try {

        // Confirm order
        if (text === "yes" && confirmationId) {
            await placeOrder();
        }

        // Cancel order confirmation
        else if (text === "no" && confirmationId) {
            confirmationId = null;

            sessionStorage.removeItem("twiggy_confirmation_id");
            sessionStorage.removeItem("twiggy_budget_confirmation_pending");

            addMessage("Order confirmation cancelled.");
        }

        // Restaurants
        else if (
            text.includes("restaurant") ||
            text.includes("food places")
        ) {
            const profile = JSON.parse(
                localStorage.getItem("twiggy_profile") || "{}"
            );

            await searchRestaurants(profile.city || "Bengaluru");
        }

        // Menu
        else if (text.startsWith("menu ")) {
            const restaurantId =
                message.split(/\s+/)[1].toUpperCase();

            await getMenu(restaurantId);
        }

        // Add dish
        else if (text.startsWith("add ")) {
            const parts = message.split(/\s+/);

            const dishId = parts[1].toUpperCase();
            const quantity = Number(parts[2]) || 1;

            await addDish(dishId, quantity);
        }

        // Cart
        else if (text.includes("cart")) {
            await refreshCart();

            addMessage("Your cart has been updated.");
        }

        // Checkout
        else if (
            text.includes("checkout") ||
            text.includes("preview")
        ) {
            await previewOrder();
        }

        // Help
        else {
            addMessage(
                "Welcome to Twiggy Genie!\n\n" +
                "Try these commands:\n\n" +
                "Restaurants\n" +
                "Menu R001\n" +
                "Add D0006 1\n" +
                "Cart\n" +
                "Checkout\n\n" +
                "Reply YES after reviewing your order."
            );
        }

    } catch (error) {
        addMessage(error.message);
        console.error("Message Error:", error);

    } finally {
        isProcessing = false;
    }
}

// Send button
if (sendBtn) {
    sendBtn.addEventListener("click", function(event) {
        event.preventDefault();
        handleMessage();
    });
}

// Enter key
if (userInput) {
    userInput.addEventListener("keydown", function(event) {
        if (event.key === "Enter") {
            event.preventDefault();
            handleMessage();
        }
    });
}

// Prevent chat form submission
if (sendBtn) {
    const chatForm = sendBtn.closest("form");

    if (chatForm) {
        chatForm.addEventListener("submit", function(event) {
            event.preventDefault();
        });
    }
}

// Refresh cart button
const refreshCartButton = document.getElementById("refreshCart");

if (refreshCartButton) {
    refreshCartButton.addEventListener("click", function(event) {
        event.preventDefault();
        refreshCart();
    });
}

console.log("Twiggy Genie Ready");
