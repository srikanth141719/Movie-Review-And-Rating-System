from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3

app = Flask(__name__)
# A secret key is required for secure sessions (e.g., keeping a user logged in)
app.secret_key = 'your_secret_key_here'

# --- Database Helper Function ---
def get_db_connection():
    """Connects to the database and returns the connection."""
    conn = sqlite3.connect('database.db')
    # This allows us to access columns by name (like dictionaries)
    conn.row_factory = sqlite3.Row
    return conn

# --- Authentication Routes ---

@app.route('/register', methods=('GET', 'POST'))
def register():
    """Handles user registration."""
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']  # In a real app, ALWAYS hash passwords (e.g., using werkzeug.security)
        
        conn = get_db_connection()
        try:
            # Insert the new user into the database
            # For simplicity, if username is 'admin', we'll make them an admin
            is_admin = 1 if username.lower() == 'admin' else 0
            
            conn.execute('INSERT INTO users (username, password, is_admin) VALUES (?, ?, ?)',
                         (username, password, is_admin))
            conn.commit()
            flash('Registration successful! Please log in.', 'success')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('Username already exists. Please choose a different one.', 'danger')
        finally:
            conn.close()
            
    return render_template('register.html')

@app.route('/login', methods=('GET', 'POST'))
def login():
    """Handles user login."""
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        conn = get_db_connection()
        # Find the user by username
        user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
        conn.close()
        
        # Check if user exists and password matches (Again, use hashes in production!)
        if user and user['password'] == password:
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['is_admin'] = user['is_admin']
            flash(f'Welcome back, {username}!', 'success')
            return redirect(url_for('index'))
        else:
            flash('Invalid username or password.', 'danger')
            
    return render_template('login.html')

@app.route('/logout')
def logout():
    """Clears the session to log the user out."""
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))

# --- Main App Routes ---

@app.route('/')
def index():
    """The homepage: shows a list of movies, handles search, and recommendations."""
    search_query = request.args.get('search', '')
    
    conn = get_db_connection()
    
    # 1. Search Logic
    if search_query:
        # Search for movies matching the query (case-insensitive in SQLite via LIKE)
        movies = conn.execute('''
            SELECT m.*, IFNULL(AVG(r.rating), 0) as avg_rating 
            FROM movies m 
            LEFT JOIN reviews r ON m.id = r.movie_id 
            WHERE m.title LIKE ? 
            GROUP BY m.id
        ''', ('%' + search_query + '%',)).fetchall()
    else:
        # Get all movies and their average rating
        movies = conn.execute('''
            SELECT m.*, IFNULL(AVG(r.rating), 0) as avg_rating 
            FROM movies m 
            LEFT JOIN reviews r ON m.id = r.movie_id 
            GROUP BY m.id
        ''').fetchall()
        
    # 2. Recommendation Logic: Top 3 highest rated movies
    recommendations = conn.execute('''
        SELECT m.*, IFNULL(AVG(r.rating), 0) as avg_rating 
        FROM movies m 
        JOIN reviews r ON m.id = r.movie_id 
        GROUP BY m.id 
        ORDER BY avg_rating DESC 
        LIMIT 3
    ''').fetchall()
    
    conn.close()
    return render_template('index.html', movies=movies, recommendations=recommendations, search_query=search_query)

@app.route('/movie/<int:movie_id>', methods=('GET', 'POST'))
def movie_detail(movie_id):
    """Displays movie details and handles new review submissions."""
    conn = get_db_connection()
    
    # Handle submitting a new review
    if request.method == 'POST' and 'user_id' in session:
        rating = int(request.form['rating'])
        comment = request.form['comment']
        user_id = session['user_id']
        
        conn.execute('INSERT INTO reviews (movie_id, user_id, rating, comment) VALUES (?, ?, ?, ?)',
                     (movie_id, user_id, rating, comment))
        conn.commit()
        flash('Review submitted successfully!', 'success')
        return redirect(url_for('movie_detail', movie_id=movie_id))
    
    # Get the specific movie Details and its average rating
    movie = conn.execute('''
        SELECT m.*, IFNULL(AVG(r.rating), 0) as avg_rating 
        FROM movies m 
        LEFT JOIN reviews r ON m.id = r.movie_id 
        WHERE m.id = ?
        GROUP BY m.id
    ''', (movie_id,)).fetchone()
    
    # Get all reviews for this movie, including the username of the reviewer
    reviews = conn.execute('''
        SELECT r.*, u.username 
        FROM reviews r 
        JOIN users u ON r.user_id = u.id 
        WHERE r.movie_id = ?
        ORDER BY r.id DESC
    ''', (movie_id,)).fetchall()
    
    conn.close()
    
    if movie is None:
        return "Movie not found", 404
        
    return render_template('movie.html', movie=movie, reviews=reviews)

# --- Admin Routes ---

@app.route('/admin', methods=('GET', 'POST'))
def admin():
    """Admin dashboard to add movies and manage content."""
    # Security check: only admins can access this page
    if not session.get('is_admin'):
        flash('You do not have permission to access that page.', 'danger')
        return redirect(url_for('index'))
        
    conn = get_db_connection()
    
    # Handing adding a new movie
    if request.method == 'POST':
        title = request.form['title']
        description = request.form['description']
        
        conn.execute('INSERT INTO movies (title, description) VALUES (?, ?)', (title, description))
        conn.commit()
        flash(f'Movie "{title}" added successfully!', 'success')
        
    movies = conn.execute('SELECT * FROM movies').fetchall()
    conn.close()
    
    return render_template('admin.html', movies=movies)

@app.route('/delete_movie/<int:movie_id>', methods=('POST',))
def delete_movie(movie_id):
    """Admin route to delete a movie and its reviews."""
    if not session.get('is_admin'):
        return redirect(url_for('index'))
        
    conn = get_db_connection()
    # Delete associated reviews first (due to foreign constraints, though SQLite might not enforce strictly unless pragma is ON)
    conn.execute('DELETE FROM reviews WHERE movie_id = ?', (movie_id,))
    conn.execute('DELETE FROM movies WHERE id = ?', (movie_id,))
    conn.commit()
    conn.close()
    
    flash('Movie deleted successfully.', 'info')
    return redirect(url_for('admin'))

@app.route('/delete_review/<int:review_id>', methods=('POST',))
def delete_review(review_id):
    """Admin route to delete an inappropriate review."""
    if not session.get('is_admin'):
        return redirect(url_for('index'))
        
    # We need the movie_id to redirect back to the correct movie page
    movie_id = request.form.get('movie_id')
    
    conn = get_db_connection()
    conn.execute('DELETE FROM reviews WHERE id = ?', (review_id,))
    conn.commit()
    conn.close()
    
    flash('Review deleted.', 'info')
    if movie_id:
        return redirect(url_for('movie_detail', movie_id=movie_id))
    return redirect(url_for('index'))

if __name__ == '__main__':
    # Run the Flask app in debug mode for easy development
    app.run(debug=True)
