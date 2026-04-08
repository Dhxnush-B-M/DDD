import re

class BaselineAgent:
    def __init__(self):
        pass
        
    def act(self, state):
        """
        Takes the environment state and returns an action based on rules:
        - WHERE -> ADD_INDEX logic
        - JOIN -> REWRITE_JOIN_ORDER
        - else -> NO_OP
        """
        sql = state.get("sql", "").upper()
        
        # Rule 1: If there's a WHERE clause, parse the column and add index
        if "WHERE" in sql:
            # Simple regex to extract column after WHERE
            match = re.search(r"WHERE\s+([\w\.]+)\s*=", sql)
            if match:
                col = match.group(1).lower()
                # If column isn't fully qualified, assume users for this dummy baseline
                if "." not in col:
                    col = f"users.{col}" 
                action = f"ADD_INDEX({col})"
                # Prevent looping if already in history
                if action not in state.get("action_history", []):
                    return action
                    
        # Rule 2: If there's a JOIN, rewrite join order
        if "JOIN" in sql:
            action = "REWRITE_JOIN_ORDER"
            # Try to avoid an infinite loop of rewriting
            if state.get("action_history", []).count(action) < 2:
                return action
                
        # Fallback
        return "NO_OP"
