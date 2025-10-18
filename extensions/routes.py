from flask import Blueprint, render_template, request, redirect, flash, url_for, session
from flask_mysqldb import MySQL
import MySQLdb.cursors

extension_bp = Blueprint('extension_bp', __name__)

@extension_bp.route('/')
def extension_index():
    return render_template('extension_index.html')

@extension_bp.route('/login', methods=['GET', 'POST'])
def extension_login():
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
                return redirect(url_for('extension_bp.extension_homepage'))
            else:
                flash("Invalid username or password", "error")
        except Exception as e:
            flash(f"An error occurred: {e}", "error")
        finally:
            cur.close()

    return render_template('extension_login.html')

@extension_bp.route('/register', methods=['GET', 'POST'])
def extension_register():
    if request.method == 'POST':
        username = request.form.get("username")
        password = request.form.get("password")
        confirm_password = request.form.get("confirm_password")
        website = request.referrer

        if password != confirm_password:
            flash("Passwords do not match", "error")
            return render_template('extension_register.html')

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
                return redirect(url_for('extension_bp.extension_index'))
        except Exception as e:
            flash(f"An error occurred: {e}", "error")
        finally:
            cur.close()

    return render_template('extension_register.html')

@extension_bp.route('/homepage')
def extension_homepage():
    user_id = session.get('userId')

    if not user_id:
        flash("You must log in first!", "error")
        return redirect(url_for('extension_bp.extension_index'))

    cur = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    try:
        cur.execute(f"SELECT * FROM user_{user_id}")
        passwords = cur.fetchall()

        return render_template('extension_homepage.html', passwords=passwords)
    except Exception as e:
        flash(f"An error occurred while fetching passwords: {e}", "error")
        return redirect(url_for('extension_bp.extension_index'))
    finally:
        cur.close()

@extension_bp.route('/add_password', methods=['GET', 'POST'])
def extension_add_password():
    user_id = session.get('userId')

    if not user_id:
        flash("You must log in first!", "error")
        return redirect(url_for('extension_bp.extension_index'))

    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        website = request.form.get('website')

        if not username or not password or not website:
            flash("All fields must be filled.", "error")
            return redirect(url_for('extension_bp.extension_add_password'))

        cur = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        try:
            alter_table_query = f"""
                ALTER TABLE user_{user_id}
                MODIFY COLUMN id INT AUTO_INCREMENT;
            """
            cur.execute(alter_table_query)
            mysql.connection.commit()

            cur.execute(f"INSERT INTO user_{user_id} (username, password, website) VALUES (%s, %s, %s)",
                        (username, password, website))
            mysql.connection.commit()

            cur.execute(f"SELECT * FROM user_{user_id} WHERE username = %s", (username,))
            added_password = cur.fetchone()

            if added_password:
                flash("Password added successfully!", "success")
            else:
                flash("An error occurred while adding the password.", "error")

            return redirect(url_for('extension_bp.extension_homepage'))

        except Exception as e:
            flash(f"An error occurred while adding the password: {e}", "error")
            return redirect(url_for('extension_bp.extension_homepage'))
        finally:
            cur.close()

    return render_template('extension_add_password.html')

@extension_bp.route('/delete-password/<int:password_id>', methods=['GET'])
def extension_delete_password(password_id):
    user_id = session.get('userId')

    if not user_id:
        flash("You must log in first!", "error")
        return redirect(url_for('extension_bp.extension_index'))

    cur = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    try:
        cur.execute(f"DELETE FROM user_{user_id} WHERE id = %s", (password_id,))
        mysql.connection.commit()

        flash("Password deleted successfully.", "success")
    except Exception as e:
        flash(f"An error occurred: {e}", "error")
    finally:
        cur.close()

    return redirect(url_for('extension_bp.extension_homepage'))