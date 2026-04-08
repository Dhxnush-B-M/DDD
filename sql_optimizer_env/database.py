import duckdb
import random
import os

def get_db_connection():
    # Deterministic sequence for fake data
    random.seed(42)
    conn = duckdb.connect(':memory:')
    
    # 1. Create users
    conn.execute('''
        CREATE TABLE users (
            id INTEGER PRIMARY KEY,
            age INTEGER,
            country VARCHAR
        )
    ''')
    
    # Insert 1500 users
    countries = ['USA', 'UK', 'Canada', 'India', 'Germany', 'France', 'Japan', 'Brazil']
    users_data = []
    for i in range(1, 1501):
        age = random.randint(18, 80)
        country = random.choice(countries)
        users_data.append((i, age, country))
    conn.executemany('INSERT INTO users VALUES (?, ?, ?)', users_data)
    
    # 2. Create products
    conn.execute('''
        CREATE TABLE products (
            id INTEGER PRIMARY KEY,
            category VARCHAR,
            price DECIMAL(10, 2)
        )
    ''')
    categories = ['Electronics', 'Books', 'Clothing', 'Home', 'Toys', 'Sports']
    products_data = []
    for i in range(1, 1501):
        cat = random.choice(categories)
        price = round(random.uniform(5.0, 1000.0), 2)
        products_data.append((i, cat, price))
    conn.executemany('INSERT INTO products VALUES (?, ?, ?)', products_data)
    
    # 3. Create orders
    conn.execute('''
        CREATE TABLE orders (
            id INTEGER PRIMARY KEY,
            user_id INTEGER,
            product_id INTEGER,
            amount DECIMAL(10, 2),
            created_at VARCHAR
        )
    ''')
    orders_data = []
    for i in range(1, 5001):
        u_id = random.randint(1, 1500)
        p_id = random.randint(1, 1500)
        amount = round(random.uniform(5.0, 5000.0), 2)
        year = random.randint(2020, 2023)
        month = random.randint(1, 12)
        day = random.randint(1, 28)
        created_at = f"{year}-{month:02d}-{day:02d}"
        orders_data.append((i, u_id, p_id, amount, created_at))
    conn.executemany('INSERT INTO orders VALUES (?, ?, ?, ?, ?)', orders_data)
    
    return conn

def get_cost(query, conn):
    """
    Computes a deterministic cost proxy for a given SQL query using DuckDB's EXPLAIN.
    It applies heavily weighted penalties for sequential scans versus indexed lookups.
    """
    try:
        plan_rows = conn.execute("EXPLAIN " + query).fetchall()
        plan_text = "\\n".join([str(row) for row in plan_rows])
        
        cost = len(plan_text) # Base cost dependent on syntactic planner length
        cost += 10000 * plan_text.count("SEQ_SCAN")
        # In general, if there's no sequence scan, cost plummets. 
        # Hashes and sorts have moderate cost.
        cost += 5000 * plan_text.count("HASH_JOIN") 
        cost += 100 * plan_text.count("INDEX_SCAN")
        return cost
    except Exception as e:
        return 999999 # Invalid SQL penalty cost
