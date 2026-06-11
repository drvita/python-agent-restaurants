from langchain_core.tools import tool
from langchain_core.runnables import RunnableConfig
from src.agent.utils.checkpoint import get_db_connection

@tool
def get_company_info() -> str:
    """Returns general restaurant information for Sushi Midori, including location, business hours, and contact info."""
    return (
        "=== Sushi Midori ===\n"
        "Description: Authentic Japanese sushi made with fresh, high-quality ingredients and a unique touch.\n"
        "Address: Av. Lapislazuli 211 local 1, Villa de Alvarez, Mexico.\n"
        "Business Hours: Tuesday to Sunday, from 2:00 PM to 10:00 PM.\n"
        "Contact: Phone: 312 101 9259 | Email: sushimidoricol@hotmail.com.\n"
        "Services: Dine-in, terrace or outdoor seating, store pickup, and delivery service (with extra cost).\n"
        "Shipping Policies: Estimated delivery time: 50 to 90 minutes."
    )

@tool
def register_complaint(description: str, config: RunnableConfig) -> str:
    """Registers a customer complaint or suggestion in the database for team follow-up.
    
    Args:
        description: The full details of the complaint or issue (e.g. cold food, late delivery).
    """
    thread_id = config.get("configurable", {}).get("thread_id", "default_thread")
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO complaints (thread_id, description) VALUES (?, ?)",
        (thread_id, description)
    )
    conn.commit()
    conn.close()
    
    return "Complaint registered successfully. Thank you for your feedback, our customer service team will get in touch with you shortly."
