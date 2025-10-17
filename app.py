from flask import Flask, render_template, request, redirect, url_for, flash, session
import mysql.connector
from datetime import datetime
from contextlib import contextmanager
from functools import wraps

app = Flask(__name__)
app.secret_key = 'your_secret_key_here_change_in_production'

# Database Configuration
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '2006',
    'database': 'meplus_lifestyle'
}


@contextmanager
def get_db_connection():
    """Context manager for database connections"""
    conn = mysql.connector.connect(**DB_CONFIG)
    try:
        yield conn
    finally:
        conn.close()


def get_db_cursor(conn):
    """Get cursor with dictionary results"""
    return conn.cursor(dictionary=True)


def login_required(f):
    """Decorator for routes that require login"""

    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login first.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)

    return decorated_function


# ============================================
# AUTHENTICATION
# ============================================

@app.route('/login', methods=['GET', 'POST'])
def login():
    """User login"""
    # If user is already logged in, redirect to home
    if 'user_id' in session:
        return redirect(url_for('index'))

    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        with get_db_connection() as conn:
            cursor = get_db_cursor(conn)
            cursor.execute("SELECT * FROM Users WHERE Username = %s", (username,))
            user = cursor.fetchone()

            if user and user['PasswordHash'] == password:
                session['user_id'] = user['UserID']
                session['username'] = user['Username']
                flash('Login successful!', 'success')
                return redirect(url_for('index'))
            else:
                flash('Invalid username or password', 'error')

    return render_template('login.html')


@app.route('/logout')
def logout():
    """User logout"""
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))


@app.route('/register', methods=['GET', 'POST'])
def register():
    """User registration"""
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        email = request.form['email']
        full_name = request.form.get('full_name', '')

        with get_db_connection() as conn:
            cursor = get_db_cursor(conn)

            cursor.execute("SELECT Username FROM Users WHERE Username = %s", (username,))
            existing_user = cursor.fetchone()

            if existing_user:
                flash('Username already exists. Please choose a different username.', 'error')
                return render_template('register.html')

            cursor.execute("SELECT Email FROM Users WHERE Email = %s", (email,))
            existing_email = cursor.fetchone()

            if existing_email:
                flash('Email already registered. Please use a different email.', 'error')
                return render_template('register.html')

            try:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO Users (Username, PasswordHash, Email, FullName, IsActive)
                    VALUES (%s, %s, %s, %s, 1)
                """, (username, password, email, full_name))
                conn.commit()
                flash('Registration successful! Please login.', 'success')
                return redirect(url_for('login'))
            except mysql.connector.Error as e:
                conn.rollback()
                flash('An error occurred during registration. Please try again.', 'error')
                return render_template('register.html')

    return render_template('register.html')


# ============================================
# HOME PAGE & DASHBOARD
# ============================================

@app.route('/')
@login_required
def index():
    """Home page with active reminders and today's tasks"""
    user_id = session['user_id']

    with get_db_connection() as conn:
        cursor = get_db_cursor(conn)

        today = datetime.now().date()
        current_day = datetime.now().strftime('%A')

        # Get tasks for today
        cursor.execute("""
            SELECT t.*, c.CategoryName, c.CategoryColor, c.CategoryIcon
            FROM Tasks t
            LEFT JOIN Categories c ON t.CategoryID = c.CategoryID
            WHERE t.UserID = %s AND t.TaskDate = %s AND t.IsCompleted = FALSE
            ORDER BY t.ReminderTime
        """, (user_id, today))
        today_tasks = cursor.fetchall()

        # Get tasks with reminders for today
        cursor.execute("""
            SELECT t.TaskID as id, t.TaskTitle as title, t.TaskDescription as description,
                   t.ReminderTime as reminder_time, c.CategoryName as category_name, 
                   c.CategoryColor as category_color
            FROM Tasks t
            LEFT JOIN Categories c ON t.CategoryID = c.CategoryID
            WHERE t.UserID = %s 
            AND t.TaskDate = %s 
            AND t.ReminderTime IS NOT NULL
            AND t.IsCompleted = FALSE
            ORDER BY t.ReminderTime
        """, (user_id, today))
        reminders = cursor.fetchall()

        # Fix task format for today_tasks
        formatted_tasks = []
        for task in today_tasks:
            formatted_tasks.append({
                'id': task['TaskID'],
                'title': task['TaskTitle'],
                'description': task['TaskDescription'],
                'reminder_time': task['ReminderTime'],
                'category_name': task['CategoryName'],
                'category_color': task['CategoryColor']
            })

        # Get completion statistics for today
        cursor.execute("""
            SELECT 
                COUNT(*) as total,
                SUM(CASE WHEN IsCompleted = TRUE THEN 1 ELSE 0 END) as completed
            FROM Tasks
            WHERE UserID = %s AND TaskDate = %s
        """, (user_id, today))
        stats = cursor.fetchone()

    return render_template('index.html',
                           reminders=reminders,
                           today_tasks=formatted_tasks,
                           stats=stats,
                           current_day=current_day)


# ============================================
# CATEGORY MANAGEMENT
# ============================================

@app.route('/categories')
@login_required
def categories():
    """View all categories"""
    user_id = session['user_id']

    with get_db_connection() as conn:
        cursor = get_db_cursor(conn)
        cursor.execute("""
            SELECT c.CategoryID as id, c.CategoryName as name, 
                   c.CategoryColor as color, c.CategoryIcon as icon,
                   c.CreatedAt as created_at, COUNT(t.TaskID) as TaskCount
            FROM Categories c
            LEFT JOIN Tasks t ON c.CategoryID = t.CategoryID AND t.IsCompleted = FALSE
            WHERE c.UserID = %s
            GROUP BY c.CategoryID
            ORDER BY c.DisplayOrder
        """, (user_id,))
        categories = cursor.fetchall()

    return render_template('categories.html', categories=categories)


@app.route('/category/add', methods=['GET', 'POST'])
@login_required
def add_category():
    """Add new category"""
    if request.method == 'POST':
        user_id = session['user_id']
        name = request.form['name']
        color = request.form.get('color', '#D4A5A5')
        icon = request.form.get('icon', '📋')

        with get_db_connection() as conn:
            cursor = get_db_cursor(conn)
            try:
                cursor.execute("SELECT MAX(DisplayOrder) as MaxOrder FROM Categories WHERE UserID = %s", (user_id,))
                result = cursor.fetchone()
                next_order = (result['MaxOrder'] or 0) + 1

                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO Categories (UserID, CategoryName, CategoryColor, CategoryIcon, DisplayOrder)
                    VALUES (%s, %s, %s, %s, %s)
                """, (user_id, name, color, icon, next_order))
                conn.commit()
                flash('Category added successfully!', 'success')
                return redirect(url_for('categories'))
            except mysql.connector.Error as e:
                flash('Error adding category.', 'error')

    return render_template('add_category.html')


@app.route('/category/delete/<int:category_id>')
@login_required
def delete_category(category_id):
    """Delete category"""
    user_id = session['user_id']

    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM Categories WHERE CategoryID = %s AND UserID = %s",
                       (category_id, user_id))
        conn.commit()

    flash('Category deleted!', 'info')
    return redirect(url_for('categories'))


# ============================================
# TASK MANAGEMENT
# ============================================

@app.route('/tasks')
@login_required
def tasks():
    """View all tasks by category"""
    user_id = session['user_id']

    with get_db_connection() as conn:
        cursor = get_db_cursor(conn)

        cursor.execute("""
            SELECT t.TaskID as id, t.TaskTitle as title, 
                   t.TaskDescription as description, t.TaskDate,
                   t.IsCompleted as is_completed, t.ReminderTime as reminder_time,
                   t.CategoryID as category_id,
                   DAYNAME(t.TaskDate) as day_of_week,
                   c.CategoryName as category_name, c.CategoryColor as category_color
            FROM Tasks t
            LEFT JOIN Categories c ON t.CategoryID = c.CategoryID
            WHERE t.UserID = %s
            ORDER BY t.TaskDate DESC, t.ReminderTime
        """, (user_id,))
        all_tasks = cursor.fetchall()

        cursor.execute("""
            SELECT CategoryID as id, CategoryName as name, 
                   CategoryColor as color, CategoryIcon as icon
            FROM Categories 
            WHERE UserID = %s 
            ORDER BY DisplayOrder
        """, (user_id,))
        categories = cursor.fetchall()

    return render_template('tasks.html', tasks=all_tasks, categories=categories)


@app.route('/task/add', methods=['GET', 'POST'])
@login_required
def add_task():
    """Add new task"""
    if request.method == 'POST':
        user_id = session['user_id']
        title = request.form['title']
        description = request.form.get('description', '')
        category_id = request.form.get('category_id')
        task_date = request.form['task_date']
        reminder_time = request.form.get('reminder_time')
        priority = request.form.get('priority', 'Medium')

        if not category_id:
            category_id = None
        if not reminder_time:
            reminder_time = None

        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO Tasks 
                (UserID, CategoryID, TaskTitle, TaskDescription, TaskDate, 
                 ReminderTime, Priority, IsCompleted)
                VALUES (%s, %s, %s, %s, %s, %s, %s, FALSE)
            """, (user_id, category_id, title, description, task_date, reminder_time, priority))
            conn.commit()
            flash('Task added successfully!', 'success')
            return redirect(url_for('tasks'))

    user_id = session['user_id']
    with get_db_connection() as conn:
        cursor = get_db_cursor(conn)
        cursor.execute("SELECT * FROM Categories WHERE UserID = %s ORDER BY DisplayOrder", (user_id,))
        categories = cursor.fetchall()

    return render_template('add_task.html', categories=categories)


@app.route('/task/complete/<int:task_id>')
@login_required
def complete_task(task_id):
    """Mark task as completed"""
    user_id = session['user_id']

    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE Tasks 
            SET IsCompleted = TRUE, CompletedAt = NOW()
            WHERE TaskID = %s AND UserID = %s
        """, (task_id, user_id))
        conn.commit()

    flash('Task marked as completed!', 'success')
    return redirect(request.referrer or url_for('index'))


@app.route('/task/uncomplete/<int:task_id>')
@login_required
def uncomplete_task(task_id):
    """Mark task as pending"""
    user_id = session['user_id']

    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE Tasks 
            SET IsCompleted = FALSE, CompletedAt = NULL
            WHERE TaskID = %s AND UserID = %s
        """, (task_id, user_id))
        conn.commit()

    flash('Task marked as pending!', 'info')
    return redirect(request.referrer or url_for('index'))


@app.route('/task/delete/<int:task_id>')
@login_required
def delete_task(task_id):
    """Delete task"""
    user_id = session['user_id']

    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM Tasks WHERE TaskID = %s AND UserID = %s", (task_id, user_id))
        conn.commit()

    flash('Task deleted!', 'info')
    return redirect(request.referrer or url_for('tasks'))


# ============================================
# WEEKLY PLANNER
# ============================================

@app.route('/planner')
@login_required
def planner():
    """Weekly planner view"""
    user_id = session['user_id']
    days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']

    with get_db_connection() as conn:
        cursor = get_db_cursor(conn)

        cursor.execute("""
            SELECT t.TaskID as id, t.TaskTitle as title,
                   t.TaskDescription as description, t.IsCompleted as is_completed,
                   t.ReminderTime as reminder_time,
                   c.CategoryName as category_name, c.CategoryColor as category_color,
                   DAYNAME(t.TaskDate) as DayName
            FROM Tasks t
            LEFT JOIN Categories c ON t.CategoryID = c.CategoryID
            WHERE t.UserID = %s 
            AND YEARWEEK(t.TaskDate, 1) = YEARWEEK(CURDATE(), 1)
            ORDER BY t.TaskDate, t.ReminderTime
        """, (user_id,))
        all_tasks = cursor.fetchall()

        weekly_tasks = {day: [] for day in days}
        for task in all_tasks:
            day_name = task.get('DayName')
            if day_name in weekly_tasks:
                weekly_tasks[day_name].append(task)

    return render_template('planner.html', weekly_tasks=weekly_tasks, days=days)


# ============================================
# CALENDAR VIEW
# ============================================

@app.route('/calendar')
@login_required
def calendar_view():
    """Calendar view of tasks"""
    user_id = session['user_id']

    with get_db_connection() as conn:
        cursor = get_db_cursor(conn)
        cursor.execute("""
            SELECT t.TaskID, t.TaskTitle as title, t.IsCompleted as is_completed,
                   t.ReminderTime as reminder_time,
                   c.CategoryName as category_name, c.CategoryColor as category_color,
                   DAYNAME(t.TaskDate) as day_of_week
            FROM Tasks t
            LEFT JOIN Categories c ON t.CategoryID = c.CategoryID
            WHERE t.UserID = %s
            AND YEARWEEK(t.TaskDate, 1) = YEARWEEK(CURDATE(), 1)
            ORDER BY t.TaskDate, t.ReminderTime
        """, (user_id,))
        all_tasks = cursor.fetchall()

    days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    return render_template('calendar.html', tasks=all_tasks, days=days)


if __name__ == '__main__':
    app.run(debug=True)