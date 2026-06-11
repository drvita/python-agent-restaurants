from langchain_core.tools import tool
from langchain_core.runnables import RunnableConfig
from src.agent.utils.checkpoint import get_db_connection

@tool
def view_cart(config: RunnableConfig) -> str:
    """Displays the products currently added to the user's shopping cart."""
    thread_id = config.get("configurable", {}).get("thread_id", "default_thread")
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT product_id, name, quantity, price, notes FROM cart WHERE thread_id = ?",
        (thread_id,)
    )
    rows = cursor.fetchall()
    conn.close()
    
    if not rows:
        return "Your cart is empty."
    
    result = ["=== Your Current Cart ==="]
    total = 0.0
    for row in rows:
        prod_id, name, quantity, price, notes = row
        subtotal = quantity * price
        total += subtotal
        notes_text = f" ({notes})" if notes else ""
        result.append(f"- [{prod_id}] {name} x{quantity}: ${subtotal:.2f}{notes_text}")
    
    result.append(f"\nTotal: ${total:.2f}")
    return "\n".join(result)

@tool
def add_to_cart(
    product_id: str,
    name: str,
    quantity: int,
    price: float,
    notes: str = "",
    config: RunnableConfig = None
) -> str:
    """Adds a product with its quantity, price, and optional notes/specifications to the shopping cart.
    
    Args:
        product_id: The unique product identifier (e.g. 'M01').
        name: Name of the dish.
        quantity: Number of items/portions to add.
        price: Unit price of the item.
        notes: Special cooking instructions (e.g. 'no onions', 'extra sauce').
    """
    thread_id = config.get("configurable", {}).get("thread_id", "default_thread")
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Check if the product already exists in the cart for this thread_id
    cursor.execute(
        "SELECT quantity, notes FROM cart WHERE thread_id = ? AND product_id = ?",
        (thread_id, product_id)
    )
    row = cursor.fetchone()
    
    if row:
        new_quantity = row[0] + quantity
        new_notes = notes
        if row[1] and notes:
            new_notes = f"{row[1]}, {notes}"
        elif row[1]:
            new_notes = row[1]
            
        cursor.execute(
            "UPDATE cart SET quantity = ?, notes = ? WHERE thread_id = ? AND product_id = ?",
            (new_quantity, new_notes, thread_id, product_id)
        )
    else:
        cursor.execute(
            "INSERT INTO cart (thread_id, product_id, name, quantity, price, notes) VALUES (?, ?, ?, ?, ?, ?)",
            (thread_id, product_id, name, quantity, price, notes)
        )
        
    conn.commit()
    conn.close()
    
    notes_info = f" with notes: '{notes}'" if notes else ""
    return f"Successfully added {quantity}x {name}{notes_info} to your cart."

@tool
def place_order(
    name_order: str,
    address: str = "",
    config: RunnableConfig = None
) -> str:
    """Registers, saves, and confirms the user's order.
    
    Args:
        name_order: The customer's full name for the order.
        address: Delivery address. If empty, it means the customer will pick up the order at the store.
    """
    thread_id = config.get("configurable", {}).get("thread_id", "default_thread")
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 1. Retrieve cart items for this thread
    cursor.execute(
        "SELECT product_id, name, quantity, price, notes FROM cart WHERE thread_id = ?",
        (thread_id,)
    )
    cart_items = cursor.fetchall()
    
    if not cart_items:
        conn.close()
        return "Cannot place an order with an empty cart. Please search the menu and add some items first."
        
    try:
        # 2. Insert into orders table
        cursor.execute(
            "INSERT INTO orders (name_order, address, user_id) VALUES (?, ?, ?)",
            (name_order, address, thread_id)
        )
        order_id = cursor.lastrowid
        
        # 3. Insert items into order_items table
        for item in cart_items:
            prod_id, name, qty, price, notes = item
            cursor.execute(
                """
                INSERT INTO order_items (order_id, product_id, name, quantity, price, notes)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (order_id, prod_id, name, qty, price, notes)
            )
            
        # 4. Clear the cart
        cursor.execute("DELETE FROM cart WHERE thread_id = ?", (thread_id,))
        
        conn.commit()
        
        delivery_info = f"to be delivered at '{address}'" if address else "for pick up at the store"
        return f"Order #{order_id} placed successfully for '{name_order}' {delivery_info}! Your food is being prepared."
    except Exception as e:
        conn.rollback()
        return f"Error placing your order: {str(e)}"
    finally:
        conn.close()
