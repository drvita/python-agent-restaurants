import json
import math
from langchain_core.tools import tool
from src.agent.utils.llm import get_embeddings
from src.agent.utils.checkpoint import get_db_connection

def _cosine_similarity(a, b) -> float:
    """Calculates the cosine similarity between two vectors without external dependencies."""
    dot_product = sum(x * y for x, y in zip(a, b))
    magnitude_a = math.sqrt(sum(x * x for x in a))
    magnitude_b = math.sqrt(sum(x * x for x in b))
    if magnitude_a == 0 or magnitude_b == 0:
        return 0.0
    return dot_product / (magnitude_a * magnitude_b)

@tool
def search_menu(query: str, category: str = "") -> str:
    """Performs a semantic search on Sushi Midori's menu to find matching dishes.
    
    Allows searching by ingredients, taste, or style of dish, and optionally filtering by category.
    
    Args:
        query: Search term or ingredient (e.g. 'shrimp', 'rice', 'sweet dessert').
        category: Optional category filter (e.g. 'Tempura', 'Tepanyaki', 'Comida China', 'Especialidades', 'Sopas', 'Yakimeshi', 'De la Cocina', 'Bebidas', 'Postres').
    """
    try:
        # 1. Generate embedding for the search query
        query_vector = get_embeddings().embed_query(query)
        
        # 2. Retrieve dishes from SQLite menu table (optionally filtering by category)
        conn = get_db_connection()
        cursor = conn.cursor()
        
        if category:
            cursor.execute(
                "SELECT id, name, category, description, availability, price, vector FROM menu WHERE LOWER(category) = LOWER(?)",
                (category.strip(),)
            )
        else:
            cursor.execute(
                "SELECT id, name, category, description, availability, price, vector FROM menu"
            )
            
        rows = cursor.fetchall()
        conn.close()
        
        if not rows:
            return f"No dishes found matching the category '{category}'." if category else "No dishes found in the menu."
            
        # 3. Compute cosine similarity for each retrieved dish
        matches = []
        for row in rows:
            dish_id, name, cat, desc, availability, price, vector_str = row
            # Deserialize the stored JSON vector
            vector = json.loads(vector_str)
            sim = _cosine_similarity(query_vector, vector)
            
            item = {
                "id": dish_id,
                "name": name,
                "category": cat,
                "description": desc,
                "availability": bool(availability),
                "price": price
            }
            matches.append((item, sim))
            
        # 4. Sort by similarity in descending order and select top 3
        matches.sort(key=lambda x: x[1], reverse=True)
        top_matches = matches[:3]
        
        output = ["=== Menu Search Results ==="]
        for item, sim in top_matches:
            status = "Available" if item["availability"] else "Temporarily unavailable"
            output.append(
                f"- ID: {item['id']} | {item['name']} ({item['category']}) - ${item['price']:.2f} ({status}) [Relevance: {sim:.2%}]\n"
                f"  Description: {item['description']}"
            )
        return "\n\n".join(output)
    except Exception as e:
        return f"Error while performing semantic menu search: {str(e)}"
