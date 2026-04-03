from flask import Flask, render_template, request, redirect, session, url_for, flash
from datetime import datetime, timedelta
import sqlite3




app = Flask(__name__, template_folder='templates')
app.secret_key = 'your_secret_key'


def get_db_connection():
    conn = sqlite3.connect('lms.db')
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db_connection()
    conn.execute('''
    CREATE TABLE IF NOT EXISTS users (
        name TEXT NOT NULL,
        username TEXT PRIMARY KEY,
        password TEXT NOT NULL,
        gender TEXT NOT NULL,
        role TEXT NOT NULL
    )
''')

    conn.execute('''
    CREATE TABLE IF NOT EXISTS books (
        Bookid INTEGER PRIMARY KEY AUTOINCREMENT,
        Bookname TEXT NOT NULL,
        Author TEXT NOT NULL,
        Genre TEXT NOT NULL,
        Bookissuedby TEXT,
        Bookissue DATE,
        Bookreturned DATE,
        FOREIGN KEY (Bookissuedby) REFERENCES users(username)
    )
''')

    conn.execute('''
    CREATE TABLE IF NOT EXISTS Transactions (
        Transac_id INTEGER PRIMARY KEY AUTOINCREMENT,
        Bkid INTEGER REFERENCES books(Bookid),
        IssuedBy TEXT REFERENCES users(username),
        Fine_amt REAL
    )
''')


    conn.commit()
    conn.close()
@app.route('/log')
def log():
    return render_template('login.html')
@app.route('/')
def home():
    return render_template('Registration.html')
@app.route('/retlib')
def retstd():
    return render_template('libdash.html')
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
       
        name = request.form.get('name')
        username = request.form.get('username')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        gender = request.form.get('gender')
        role = request.form.get('role')  

        
        if not (name and username and password and gender and role):
            flash("All fields are required.", "error")
            return render_template('Registration.html')

        
        if password != confirm_password:
            flash('Confirm Password does not match Password!', 'error')
            return render_template('Registration.html')

        
        conn = get_db_connection()
        conn.execute('INSERT INTO users (name, username, password, gender, role) VALUES (?, ?, ?, ?, ?)',
                     (name, username, password, gender, role))
        conn.commit()
        conn.close()

        reg="Registration successful! Please log in"
        flash('Registration successful! Please log in.', 'success')
        return render_template('Registration.html',reg=reg)
    return render_template('Registration.html')
@app.route("/ret")
def ret():
    return render_template('return.html')
    
@app.route('/issret')
def issbk():
    return render_template('issret.html')
@app.route("/libsbv")
def libsbv():
    return render_template('libbksvw.html')

@app.route("/login", methods=['POST'])
def login():
    username = request.form['username']
    password = request.form['password']

    
    conn = get_db_connection()
    user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
    nm=   conn.execute('SELECT name from users where username=?',(username,))
    rows=nm.fetchall()
    for rows in rows:
       n=rows['name']
    
    conn.close()

    if user is None:
        usr="Username not found"
        pas=" "
        flash('Username not found.', 'error')
        return render_template('login.html',usr=usr,pas=pas)

    
    if user['password']!= password:
        pas="password incorrect Please try again!!!"
        usr=" "
        flash('Incorrect password.', 'error')
        return render_template('login.html',pas=pas,usr=usr)

    
    role = user['role']
    session['username'] = username
    session['role'] = role

    
    if role == 'librarian':
        
        flash('Welcome Librarian!', 'success')
        return render_template("libdash.html",n=n)  
    elif role == 'student':
        
        flash('Welcome Student!', 'success')
        return render_template("stddash.html",n=n)  
    else:
        flash(f'Invalid role: {role}', 'error')
        return redirect(url_for('home'))


@app.route("/loadbooks")
def ldbks():
    cn = get_db_connection()
    cur = cn.cursor()
    username = session.get('username')
    if username:
        cur.execute("SELECT bookid, Bookname, Author,Bookissue ,Bookreturned FROM books WHERE Bookissuedby = ?", (username,))
        rows = cur.fetchall()
        cn.close()
        return render_template('booklist.html', rows=rows)
    cn.close()
    return redirect(url_for('home'))



@app.route("/booksearch")
def booksearch():
    return render_template('booksear.html')

@app.route("/stdret")
def stdrt():
    return render_template('stddash.html')

@app.route("/boksear", methods=['GET', 'POST'])
def boksear():  
    serc = []
    if request.method == 'POST':
        searval = request.form.get('Search')
        cnn = get_db_connection()
        cr = cnn.cursor()
        cr.execute("SELECT * FROM books WHERE Bookname LIKE ? OR Author LIKE ? OR Genre LIKE ?", 
                   (f'%{searval}%', f'%{searval}%', f'%{searval}%'))
        serc = cr.fetchall()
        cnn.close()
    return render_template('booksear.html', serc=serc)
# Add book form
@app.route("/adbk")
def adbk():
    return render_template('addbks.html')

# Add a book to the database
@app.route("/addbook", methods=['POST'])
def add_book():
    if request.method == 'POST':
        
        book_name = request.form['book_name']
        author = request.form['author']
        genre = request.form['genre']
        tr = get_db_connection()
        try:
            tr.execute("INSERT INTO books (Bookname, Author, Genre) VALUES (?, ?, ?)",
           (book_name, author, genre))
            tr.commit()
            abk="Book added successfully"
            return render_template('addbks.html',abk=abk)
        except sqlite3.IntegrityError:
            tr.rollback()
            flash("Book ID already exists!", "error")
        finally:
            tr.close()
    return render_template('addbks.html')


@app.route("/isre", methods=['GET', 'POST'])
def issue_book():
    conn = get_db_connection()
    cur = conn.cursor()

    
    

    if request.method == 'POST':
        book_id = request.form.get('book_id')
        issued_by = request.form.get('issued_by')
        issue_date = request.form.get('issue_date')

        # Validate input
        if not (book_id and issued_by and issue_date):
            flash("All fields are required.", "danger")
            

        # Fetch current user from session
        current_user = session.get('username')
        if issued_by == current_user:
            flsh=" Book already issued."
            return render_template('issret.html')

        
        try:
            issue_date = request.form.get('issue_date')
            issue_date_obj = datetime.strptime(issue_date, '%Y-%m-%d')
             
            return_date = (issue_date_obj + timedelta(days=14)).strftime('%Y-%m-%d')

        
            cur.execute("""
                UPDATE books 
                SET Bookissuedby = ?, Bookissue = ?, Bookreturned = ? 
                WHERE Bookid = ?
            """, (issued_by, issue_date, return_date, book_id))
            
            conn.commit()
            flsh="Book  successfully issued "

        except sqlite3.Error as e:
            conn.rollback()
            flash(f"Error issuing book: {e}", "danger")
        except ValueError:
            flash("Invalid date format. Please use YYYY-MM-DD.", "danger")

    cur.close()
    conn.close()
    return render_template('issret.html',flsh=flsh)
@app.route('/libbooks', methods=['GET'])
def libbooks():
    books = []
    try:
        
        nc = get_db_connection()
        rc = nc.cursor()
        
        rc.execute("SELECT bookid, Bookname, Author,Genre,Bookissuedby ,Bookissue,Bookreturned FROM books")
        books = rc.fetchall()  
    except Exception as e:
        
        print(f"An error occurred: {e}")
    finally:
        
        if 'nc' in locals() and nc:
            nc.close()
    return render_template('libbksvw.html', books=books)

    
@app.route('/return', methods=['POST'])
def return_book():
    username = request.form['username']
    book_id = request.form['book_id']
    fine_amount = 500.0  
    conn = get_db_connection()
    
    try:
        
        book = conn.execute('SELECT * FROM books WHERE Bookissuedby = ? AND Bookid = ?', (username, book_id)).fetchone()
        
        if book:
            
            return_date = book['Bookreturned']
            today = datetime.now().date()
            
            if return_date and datetime.strptime(return_date, '%Y-%m-%d').date() < today:
                
                conn.execute(
                    'INSERT INTO Transactions (Bkid, IssuedBy, Fine_amt) VALUES (?, ?, ?)',
                    (book_id, username, fine_amount)
                )
                finestat=f"Book returned late. A fine of {fine_amount} Rs has been issued."
            else:
                finestat="Book returned on time. No fine issued."
            
                
            # Update the book record to remove issued details
            conn.execute('UPDATE books SET Bookissuedby = NULL, Bookissue = NULL, Bookreturned = NULL WHERE Bookissuedby = ? AND Bookid = ?', (username, book_id))
            conn.commit()
            message="Book returned successfully."
        else:
            message="Book not found or not issued to this user."
            finestat=""
    except Exception as e:
        conn.rollback()
        flash(f"An error occurred: {e}", "danger")
    finally:
        conn.close()
    
    return render_template('return.html',message=message,finestat=finestat)



if __name__ == '__main__':
    init_db()
    app.run(debug=True, port=5000)
