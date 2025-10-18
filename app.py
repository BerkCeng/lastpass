from flask import Flask, render_template, request, redirect, flash, url_for, session
from flask_mysqldb import MySQL
import MySQLdb.cursors
import secrets

from extensions import extension_bp

app = Flask(__name__, static_url_path='/static')
app.secret_key = secrets.token_hex(16)

app.config['MYSQL_HOST'] = 'your_host'
app.config['MYSQL_USER'] = 'your_username'
app.config['MYSQL_PASSWORD'] = 'your_password'
app.config['MYSQL_DB'] = 'your_database'

mysql = MySQL(app)

app.register_blueprint(extension_bp, url_prefix='/extension')


@app.route('/')
def index():
    return render_template('login.html')

@app.route('/login', methods=['POST'])
def login():
    if request.method == 'POST':
        username = request.form.get("username")
        password = request.form.get("password")

        cur = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        try:
            cur.execute('SELECT * FROM users WHERE username = %s AND password = %s', (username, password))
            user = cur.fetchone()

            if user:
                user_id = user['ID']
                session['userId'] = user_id
                return redirect(url_for('homepage'))
            else:
                print("Hatalı kullanıcı adı veya şifre")
                flash("Hatalı kullanıcı adı veya şifre", "error")
        except Exception as e:
            print(f"Hata oluştu: {e}")
        finally:
            cur.close()

    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get("username")
        password = request.form.get("password")
        confirm_password = request.form.get("confirm_password")
        website = request.referrer

        if password != confirm_password:
            flash("Passwords do not match", "error")
            return render_template('register.html')

        cur = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        try:
            cur.execute('SELECT * FROM users WHERE username = %s', (username,))
            user = cur.fetchone()

            if user:
                flash("Username already exists", "error")
            else:
                cur.execute('SELECT MAX(ID) FROM users')
                result = cur.fetchone()
                new_id = result['MAX(ID)'] + 1 if result['MAX(ID)'] is not None else 1

                cur.execute('INSERT INTO users (ID, username, password, website) VALUES (%s, %s, %s, %s)',
                            (new_id, username, password, website))
                mysql.connection.commit()

                create_table_query = f"""
                    CREATE TABLE IF NOT EXISTS user_{new_id} (
                        id INT AUTO_INCREMENT PRIMARY KEY,
                        username VARCHAR(255) NOT NULL,
                        password VARCHAR(255) NOT NULL,
                        website VARCHAR(255) NOT NULL
                    );
                """
                cur.execute(create_table_query)
                mysql.connection.commit()

                cur.execute(f"INSERT INTO user_{new_id} (username, password, website) VALUES (%s, %s, %s)",
                            (username, password, website))
                mysql.connection.commit()

                flash("Registration successful! Please log in.", "success")
                return redirect(url_for('index'))
        except Exception as e:
            print(f"An error occurred: {e}")
        finally:
            cur.close()

    return render_template('register.html')

@app.route('/homepage')
def homepage():
    user_id = session.get('userId')

    if not user_id:
        flash("Önce giriş yapmalısınız!", "error")
        return redirect(url_for('index'))

    cur = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    try:
        cur.execute(f"SELECT * FROM user_{user_id}")
        passwords = cur.fetchall()

        return render_template('homepage.html', passwords=passwords)
    except Exception as e:
        print(f"Şifreleri alırken hata oluştu: {e}")
        flash("Şifrelerinizi alırken bir hata oluştu.", "error")
        return redirect(url_for('index'))
    finally:
        cur.close()

@app.route('/add_password', methods=['GET', 'POST'])
def add_password():
    user_id = session.get('userId')

    if not user_id:
        flash("Önce giriş yapmalısınız!", "error")
        return redirect(url_for('index'))

    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        website = request.form.get('website')

        if not username or not password or not website:
            flash("Tüm alanlar doldurulmalıdır.", "error")
            return redirect(url_for('add_password'))

        cur = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        try:
            cur.execute(f"INSERT INTO user_{user_id} (username, password, website) VALUES (%s, %s, %s)",
                        (username, password, website))
            mysql.connection.commit()

            cur.execute(f"SELECT * FROM user_{user_id} WHERE username = %s", (username,))
            added_password = cur.fetchone()

            if added_password:
                flash("Şifre başarıyla eklendi!", "success")
            else:
                flash("Şifre eklenirken bir hata oluştu.", "error")

            return redirect(url_for('homepage'))

        except Exception as e:
            print(f"Şifre eklerken hata oluştu: {e}")
            flash(f"Şifre eklerken bir hata oluştu: {e}", "error")
            return redirect(url_for('homepage'))
        finally:
            cur.close()

    return render_template('add_password.html')

@app.route('/delete-password/<int:password_id>', methods=['GET'])
def delete_password(password_id):
    user_id = session.get('userId')

    if not user_id:
        flash("Önce giriş yapmalısınız!", "error")
        return redirect(url_for('index'))

    cur = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    try:
        cur.execute(f"DELETE FROM user_{user_id} WHERE id = %s", (password_id,))
        mysql.connection.commit()

        flash("Şifre başarıyla silindi.", "success")
    except Exception as e:
        flash(f"Bir hata oluştu: {e}", "error")
    finally:
        cur.close()

    return redirect(url_for('homepage'))

if __name__ == '__main__':
    app.run(debug=True)