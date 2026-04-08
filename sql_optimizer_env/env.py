from database import get_db_connection, get_cost
from actions import apply_action

class SQLOptimizerEnv:
    def __init__(self):
        self.conn = get_db_connection()
        self.current_sql = ""
        self.schema = {
            "users": ["id", "age", "country"],
            "products": ["id", "category", "price"],
            "orders": ["id", "user_id", "product_id", "amount", "created_at"]
        }
        self.indexes = set()
        self.action_history = []
        self.previous_cost = 0
        self.initial_cost = 0

    def reset(self, initial_sql=""):
        # Reset DB state / remove old indexes
        for idx in list(self.indexes):
            try:
                self.conn.execute(f"DROP INDEX {idx}")
            except:
                pass
                
        self.indexes = set()
        self.current_sql = initial_sql
        self.action_history = []
        
        self.previous_cost = get_cost(initial_sql, self.conn)
        self.initial_cost = self.previous_cost
        
        return self.get_state()

    def step(self, action):
        old_cost = self.previous_cost
        
        # Apply action
        new_sql, new_indexes = apply_action(action, self.current_sql, self.conn, self.indexes)
        self.current_sql = new_sql
        self.indexes = new_indexes
        self.action_history.append(action)
        
        # Calculate new cost
        new_cost = get_cost(new_sql, self.conn)
        self.previous_cost = new_cost
        
        # Evaluate validity & execution
        valid_sql = False
        executes = False
        try:
            self.conn.execute(new_sql)
            valid_sql = True
            executes = True
        except Exception:
            valid_sql = False
            executes = False
            
        # Reward calculation
        if not valid_sql:
            reward = -0.2
        else:
            reward = 0.2 # valid SQL
            if executes:
                reward += 0.3 # executes successfully
                
                # Improvement calculation
                if old_cost > 0:
                    imp = (old_cost - new_cost) / old_cost
                else:
                    imp = 0.0
                    
                # We add the improvement up to a maximum of 0.5 to fit the 1.0 logic
                reward += max(0.0, min(0.5, imp))
                
        # The instructions specify "Clamp between 0 and 1." except for "invalid SQL penalty (-0.2)".
        # We will bound it strictly between 0 and 1, unless it's explicitly invalid.
        # Actually, let's clamp the reward strictly between 0 and 1, but if it is invalid, return -0.2 directly.
        if valid_sql:
            reward = max(0.0, min(1.0, reward))
        
        done = False # Environment can run for multiple steps if needed by RL logic
        
        return self.get_state(), reward, done, {}

    def get_state(self):
        return {
            "sql": self.current_sql,
            "schema": self.schema,
            "indexes": list(self.indexes),
            "action_history": self.action_history,
            "previous_cost": self.previous_cost
        }
