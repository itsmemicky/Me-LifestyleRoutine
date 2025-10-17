from datetime import datetime, date, time


class Task:
    def __init__(self, db):
        self.db = db

    def create_task(self, user_id, category_id, title, description, task_date,
                    reminder_time=None, priority="Medium"):
        try:
            query = """
                INSERT INTO Tasks 
                (UserID, CategoryID, TaskTitle, TaskDescription, TaskDate, 
                 ReminderTime, Priority, IsCompleted)
                VALUES (%s, %s, %s, %s, %s, %s, %s, FALSE)
            """
            result = self.db.execute_update(
                query,
                (user_id, category_id, title, description, task_date,
                 reminder_time, priority)
            )
            if result:
                return self.db.cursor.lastrowid
            return None
        except Exception as e:
            self.db.logger.error(f"Error creating task: {e}")
            return None

    def get_user_tasks(self, user_id, include_completed=False):
        if include_completed:
            where_clause = "WHERE t.UserID = %s"
        else:
            where_clause = "WHERE t.UserID = %s AND t.IsCompleted = FALSE"

        query = f"""
            SELECT t.*, c.CategoryName, c.CategoryColor, c.CategoryIcon
            FROM Tasks t
            LEFT JOIN Categories c ON t.CategoryID = c.CategoryID
            {where_clause}
            ORDER BY t.TaskDate, t.ReminderTime, t.Priority DESC
        """
        return self.db.execute_query(query, (user_id,))

    def get_tasks_by_date(self, user_id, task_date):
        query = """
            SELECT t.*, c.CategoryName, c.CategoryColor, c.CategoryIcon
            FROM Tasks t
            LEFT JOIN Categories c ON t.CategoryID = c.CategoryID
            WHERE t.UserID = %s AND t.TaskDate = %s
            ORDER BY t.ReminderTime, t.Priority DESC
        """
        return self.db.execute_query(query, (user_id, task_date))

    def get_weekly_tasks(self, user_id):
        query = """
            SELECT * FROM v_weekly_tasks 
            WHERE UserID = %s
            ORDER BY TaskDate, ReminderTime
        """
        return self.db.execute_query(query, (user_id,))

    def get_tasks_by_month(self, user_id, year, month):
        query = """
            SELECT t.*, c.CategoryName, c.CategoryColor, c.CategoryIcon
            FROM Tasks t
            LEFT JOIN Categories c ON t.CategoryID = c.CategoryID
            WHERE t.UserID = %s 
              AND YEAR(t.TaskDate) = %s 
              AND MONTH(t.TaskDate) = %s
            ORDER BY t.TaskDate, t.ReminderTime
        """
        return self.db.execute_query(query, (user_id, year, month))

    def get_active_reminders(self, user_id):
        query = """
            SELECT * FROM v_active_reminders
            WHERE UserID = %s
              AND TaskDate = CURDATE()
              AND ReminderTime <= CURTIME()
            ORDER BY ReminderTime DESC
            LIMIT 10
        """
        return self.db.execute_query(query, (user_id,))

    def toggle_task_completion(self, task_id):
        # First, get current status
        query_status = "SELECT IsCompleted FROM Tasks WHERE TaskID = %s"
        result = self.db.execute_query(query_status, (task_id,))

        if result:
            current_status = result[0]['IsCompleted']
            new_status = not current_status

            if new_status:
                query = """
                    UPDATE Tasks 
                    SET IsCompleted = TRUE, CompletedAt = NOW()
                    WHERE TaskID = %s
                """
            else:
                query = """
                    UPDATE Tasks 
                    SET IsCompleted = FALSE, CompletedAt = NULL
                    WHERE TaskID = %s
                """

            return self.db.execute_update(query, (task_id,))
        return False

    def update_task(self, task_id, title, description, task_date,
                    reminder_time, priority, category_id):
        query = """
            UPDATE Tasks 
            SET TaskTitle = %s, TaskDescription = %s, TaskDate = %s,
                ReminderTime = %s, Priority = %s, CategoryID = %s
            WHERE TaskID = %s
        """
        return self.db.execute_update(
            query,
            (title, description, task_date, reminder_time, priority,
             category_id, task_id)
        )

    def delete_task(self, task_id):
        query = "DELETE FROM Tasks WHERE TaskID = %s"
        return self.db.execute_update(query, (task_id,))

    def get_task_by_id(self, task_id):
        query = """
            SELECT t.*, c.CategoryName, c.CategoryColor, c.CategoryIcon
            FROM Tasks t
            LEFT JOIN Categories c ON t.CategoryID = c.CategoryID
            WHERE t.TaskID = %s
        """
        results = self.db.execute_query(query, (task_id,))
        return results[0] if results else None