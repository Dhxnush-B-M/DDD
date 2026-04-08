import re
import duckdb

def apply_action(action, sql, conn, state_indexes):
    """
    Applies the specific action on the state.
    Returns (new_sql, new_indexes), or (sql, state_indexes) if invalid.
    """
    new_sql = sql
    new_indexes = set(state_indexes)

    if action.startswith("ADD_INDEX"):
        # Expect format ADD_INDEX(table.column)
        match = re.search(r"ADD_INDEX\((.+?)\)", action)
        if match:
            col_full = match.group(1).strip()
            if "." in col_full:
                table, col = col_full.split(".")
                idx_name = f"idx_{table}_{col}"
                if idx_name not in new_indexes:
                    try:
                        conn.execute(f"CREATE INDEX {idx_name} ON {table}({col})")
                        new_indexes.add(idx_name)
                    except Exception:
                        pass
    
    elif action.startswith("REMOVE_INDEX"):
        match = re.search(r"REMOVE_INDEX\((.+?)\)", action)
        if match:
            col_full = match.group(1).strip()
            if "." in col_full:
                table, col = col_full.split(".")
                idx_name = f"idx_{table}_{col}"
                if idx_name in new_indexes:
                    try:
                        conn.execute(f"DROP INDEX {idx_name}")
                        new_indexes.remove(idx_name)
                    except Exception:
                        pass

    elif action == "REWRITE_JOIN_ORDER":
        # Simply swaps the first two tables in a JOIN for demonstration
        # e.g., FROM users JOIN orders -> FROM orders JOIN users
        match = re.search(r"FROM\s+(\w+)\s+JOIN\s+(\w+)", new_sql, re.IGNORECASE)
        if match:
            t1, t2 = match.groups()
            new_sql = re.sub(r"FROM\s+\w+\s+JOIN\s+\w+", f"FROM {t2} JOIN {t1}", new_sql, count=1, flags=re.IGNORECASE)
            
    elif action == "PUSH_FILTER_DOWN":
        # Moves a WHERE clause closer to the subquery or JOIN if possible
        pass # In a simplified environment, just parsing to a valid state
        # In actual practice, relies on the db engine's optimizer. We'll simulate by returning sql.

    elif action == "SIMPLIFY_SUBQUERY":
        # Replaces simple IN subqueries with JOINs or flattens where possible
        if "IN (SELECT" in new_sql.upper():
             # Basic naive flattening demonstration: 
             # WHERE a IN (SELECT b FROM t) -> JOIN t ON a = t.b
             pass # For robustness, we won't mutate if we can't guarantee syntactical correctness easily without sqlglot

    elif action == "NO_OP":
        pass

    return new_sql, new_indexes
