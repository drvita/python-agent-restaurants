import os
import sqlite3
from pathlib import Path
from typing import Any
from dotenv import load_dotenv
from langgraph.checkpoint.sqlite import SqliteSaver

load_dotenv()

DATABASE_TYPE = os.getenv("DATABASE_TYPE", "sqlite").lower()

def get_db_path() -> Path:
    """Returns the absolute path to the unified SQLite database file."""
    db_path = Path(__file__).resolve().parents[3] / "storage" / "demo.sqlite"
    db_path.parent.mkdir(parents=True, exist_ok=True)
    return db_path

def get_db_connection() -> sqlite3.Connection:
    """Returns an active connection to the SQLite database."""
    return sqlite3.connect(get_db_path(), check_same_thread=False)

def init_db() -> None:
    """Initializes the database tables required for the agent demo (cart, complaints, menu)."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Create cart table with English column names
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS cart (
            thread_id TEXT,
            product_id TEXT,
            name TEXT,
            quantity INTEGER,
            price REAL,
            notes TEXT,
            PRIMARY KEY (thread_id, product_id)
        )
    """)
    
    # Create complaints table with English column names
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS complaints (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            thread_id TEXT,
            description TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Create orders table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name_order TEXT,
            address TEXT,
            user_id TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Create order_items table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS order_items (
            order_id INTEGER,
            product_id TEXT,
            name TEXT,
            quantity INTEGER,
            price REAL,
            notes TEXT,
            PRIMARY KEY (order_id, product_id)
        )
    """)
    
    # Create menu table (to store products and their precalculated embeddings)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS menu (
            id INTEGER PRIMARY KEY,
            name TEXT,
            category TEXT,
            description TEXT,
            availability BOOLEAN,
            price REAL,
            vector TEXT
        )
    """)
    
    conn.commit()
    conn.close()

def populate_menu_vectors() -> None:
    """Populates the SQLite menu table from menu.csv if it is currently empty."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Check if table already has items
    cursor.execute("SELECT COUNT(*) FROM menu")
    count = cursor.fetchone()[0]
    
    if count > 0:
        conn.close()
        return

    csv_path = Path(__file__).resolve().parents[3] / "storage" / "menu.csv"
    if not csv_path.exists():
        conn.close()
        return
        
    import csv
    import json
    from src.agent.utils.llm import get_embeddings
    
    items = []
    with open(csv_path, mode="r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            items.append({
                "id": int(row["id"]),
                "name": row["name"],
                "category": row["category"],
                "description": row["description"],
                "availability": row["availability"].strip().lower() == "true",
                "price": float(row["price"])
            })
            
    if not items:
        conn.close()
        return
        
    # Generate embeddings in a single batch
    embeddings_service = get_embeddings()
    texts = [f"Dish: {item['name']}. Description: {item['description']}" for item in items]
    vectors = embeddings_service.embed_documents(texts)
    
    # Insert items with serialized vectors
    for item, vector in zip(items, vectors):
        cursor.execute(
            """
            INSERT INTO menu (id, name, category, description, availability, price, vector)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                item["id"],
                item["name"],
                item["category"],
                item["description"],
                item["availability"],
                item["price"],
                json.dumps(vector)
            )
        )
        
    conn.commit()
    conn.close()

def get_checkpointer() -> Any:
    """Returns the checkpointer configured for LangGraph state persistence.
    
    Uses SQLiteSaver for local development by default, but is structured
    to allow easily switching to PostgreSQL (PostgresSaver) in production.
    """
    if DATABASE_TYPE == "postgres":
        # Import inside block to prevent import errors in local environments without postgres deps
        from langgraph.checkpoint.postgres import PostgresSaver
        from psycopg_pool import ConnectionPool
        
        db_url = os.getenv("DATABASE_URL") or os.getenv("POSTGRES_URI")
        if not db_url:
            raise ValueError(
                "DATABASE_URL or POSTGRES_URI environment variable is required when DATABASE_TYPE=postgres."
            )
            
        # Create a connection pool for Postgres
        # open=False is safe, PostgresSaver will open the pool when needed or we open it
        pool = ConnectionPool(conninfo=db_url, max_size=10, open=False)
        saver = PostgresSaver(pool)
        
        # Ensure checkpoint tables are created in the Postgres database
        # PostgresSaver.setup() creates required tables if they don't exist
        # We run it within a temporary connection context
        with pool.connection() as conn:
            saver.setup(conn)
            
        return saver
    
    conn = get_db_connection()
    return SqliteSaver(conn)

# Automatic database initialization on import
init_db()
populate_menu_vectors()
