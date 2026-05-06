import sqlite3

# This script initializes our database with the necessary tables and some dummy data.

def initialize_database():
    # Connect to the SQLite database (this will create 'database.db' if it doesn't exist)
    connection = sqlite3.connect('database.db')
    
    # Create a cursor object to execute SQL commands
    cursor = connection.cursor()
    
    # 1. Users Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            is_admin INTEGER DEFAULT 0  -- 0 for normal user, 1 for admin
        )
    ''')
    
    # 2. Movies Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS movies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT NOT NULL
        )
    ''')
    
    # 3. Reviews Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS reviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            movie_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            rating INTEGER NOT NULL CHECK (rating >= 1 AND rating <= 5),
            comment TEXT,
            FOREIGN KEY (movie_id) REFERENCES movies (id),
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    # Insert some initial dummy data for movies
    try:
        cursor.execute("INSERT INTO movies (title, description) VALUES ('Inception', 'A thief who steals corporate secrets through the use of dream-sharing technology.')")
        cursor.execute("INSERT INTO movies (title, description) VALUES ('The Matrix', 'A computer hacker learns from mysterious rebels about the true nature of his reality.')")
    except sqlite3.IntegrityError:
        pass # Already exists

    # Commit the changes and close the connection
    connection.commit()
    connection.close()
    
    print("Database initialized successfully!")

if __name__ == '__main__':
    initialize_database()
