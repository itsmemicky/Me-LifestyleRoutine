class Category:
    def __init__(self, db):
        self.db = db

    def create_category(self, user_id, name, color="#667eea", icon="📋"):
        try:
            # Get max display order
            query_max = "SELECT MAX(DisplayOrder) as MaxOrder FROM Categories WHERE UserID = %s"
            result = self.db.execute_query(query_max, (user_id,))
            next_order = (result[0]['MaxOrder'] or 0) + 1

            query = """
                INSERT INTO Categories 
                (UserID, CategoryName, CategoryColor, CategoryIcon, DisplayOrder)
                VALUES (%s, %s, %s, %s, %s)
            """
            result = self.db.execute_update(query, (user_id, name, color, icon, next_order))
            if result:
                return self.db.cursor.lastrowid
            return None
        except Exception as e:
            self.db.logger.error(f"Error creating category: {e}")
            return None

    def get_user_categories(self, user_id):
        query = """
            SELECT c.*, COUNT(t.TaskID) as TaskCount
            FROM Categories c
            LEFT JOIN Tasks t ON c.CategoryID = t.CategoryID AND t.IsCompleted = FALSE
            WHERE c.UserID = %s
            GROUP BY c.CategoryID
            ORDER BY c.DisplayOrder
        """
        return self.db.execute_query(query, (user_id,))

    def get_category_by_id(self, category_id):
        query = "SELECT * FROM Categories WHERE CategoryID = %s"
        results = self.db.execute_query(query, (category_id,))
        return results[0] if results else None

    def update_category(self, category_id, name, color, icon):
        query = """
            UPDATE Categories 
            SET CategoryName = %s, CategoryColor = %s, CategoryIcon = %s
            WHERE CategoryID = %s
        """
        return self.db.execute_update(query, (name, color, icon, category_id))

    def delete_category(self, category_id):
        query = "DELETE FROM Categories WHERE CategoryID = %s"
        return self.db.execute_update(query, (category_id,))