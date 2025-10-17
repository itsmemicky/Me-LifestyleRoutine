from werkzeug.security import generate_password_hash, check_password_hash

class User:
    def __init__(self, db):
        self.db = db

    def create_user(self, username, password, email, full_name=""):
        try:
            password_hash = generate_password_hash(password)
            query = """
                INSERT INTO Users (Username, PasswordHash, Email, FullName, IsActive)
                VALUES (%s, %s, %s, %s, 1)
            """
            result = self.db.execute_update(query, (username, password_hash, email, full_name))
            if result:
                return self.db.cursor.lastrowid
            return None
        except Exception as e:
            self.db.logger.error(f"Error creating user: {e}")
            return None

    def get_user_by_username(self, username):
        query = "SELECT * FROM Users WHERE Username = %s"
        results = self.db.execute_query(query, (username,))
        return results[0] if results else None

    def get_user_by_id(self, user_id):
        query = "SELECT * FROM Users WHERE UserID = %s"
        results = self.db.execute_query(query, (user_id,))
        return results[0] if results else None

    def update_last_login(self, user_id):
        query = "UPDATE Users SET LastLogin = NOW() WHERE UserID = %s"
        return self.db.execute_update(query, (user_id,))

    def get_user_statistics(self, user_id):
        query = "SELECT * FROM v_user_statistics WHERE UserID = %s"
        results = self.db.execute_query(query, (user_id,))
        return results[0] if results else {}

    def update_profile(self, user_id, email, full_name):
        query = """
            UPDATE Users 
            SET Email = %s, FullName = %s 
            WHERE UserID = %s
        """
        return self.db.execute_update(query, (email, full_name, user_id))