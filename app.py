from flask import Flask, render_template, request, jsonify, session
from flask_mysqldb import MySQL
from flask_bcrypt import Bcrypt
from flask_cors import CORS
import MySQLdb.cursors

app = Flask(__name__)
app.secret_key = 'supersecret'    
CORS(app, supports_credentials=True)

app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'     
app.config['MYSQL_PASSWORD'] = ''     
app.config['MYSQL_DB'] = 'jobconnect'

mysql = MySQL(app)
bcrypt = Bcrypt(app)

@app.route('/')
def index():
    return render_template('Jobconnect-advanced.html')

@app.route('/api/register', methods=['POST'])
def register():
    data = request.get_json()
    pw_hash = bcrypt.generate_password_hash(data['password']).decode('utf-8')
    cur = mysql.connection.cursor()
    cur.execute("""INSERT INTO users (full_name,email,phone,password_hash,role,category)
                   VALUES (%s,%s,%s,%s,%s,%s)""",
                (data['full_name'], data['email'], data.get('phone'), pw_hash,
                 data['role'], data.get('category')))
    mysql.connection.commit()
    return jsonify({'message': 'registered'})

@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json()
    cur = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cur.execute("SELECT * FROM users WHERE email=%s", (data['email'],))
    user = cur.fetchone()
    if user and bcrypt.check_password_hash(user['password_hash'], data['password']):
        session['user_id'] = user['id']
        return jsonify({'message': 'ok', 'user': user})
    return jsonify({'message': 'bad credentials'}), 401

@app.route('/api/logout', methods=['POST'])
def logout():
    session.pop('user_id', None)
    return jsonify({'message': 'logged out'})

@app.route('/api/jobs', methods=['POST'])
def post_job():
    if 'user_id' not in session:
        return jsonify({'message': 'unauthorized'}), 401
    data = request.get_json()
    cur = mysql.connection.cursor()
    cur.execute("""INSERT INTO jobs (user_id,title,category,description,salary,area,landmark,city,district,map_location)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                (session['user_id'], data['title'], data['category'], data['description'],
                 data['salary'], data['area'], data['landmark'], data['city'], data['district'],
                 data['map_location']))
    mysql.connection.commit()
    return jsonify({'message': 'job posted'})

@app.route('/api/jobs', methods=['GET'])
def list_jobs():
    cur = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cur.execute("SELECT jobs.*, users.full_name as recruiter FROM jobs JOIN users ON users.id=jobs.user_id")
    return jsonify(cur.fetchall())

@app.route('/api/apply', methods=['POST'])
def apply_job():
    if 'user_id' not in session:
        return jsonify({'message': 'unauthorized'}), 401
    data = request.get_json()
    cur = mysql.connection.cursor()
    cur.execute("INSERT INTO applications (job_id,user_id) VALUES (%s,%s)", (data['job_id'], session['user_id']))
    mysql.connection.commit()
    return jsonify({'message': 'applied'})

@app.route('/api/profile', methods=['GET'])
def get_profile():
    if 'user_id' not in session:
        return jsonify({'message': 'unauthorized'}), 401
    cur = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cur.execute("SELECT * FROM users WHERE id=%s", (session['user_id'],))
    return jsonify(cur.fetchone())

@app.route('/api/profile', methods=['PUT'])
def update_profile():
    if 'user_id' not in session:
        return jsonify({'message': 'unauthorized'}), 401
    data = request.get_json()
    cur = mysql.connection.cursor()
    cur.execute("""UPDATE users SET full_name=%s,phone=%s,category=%s,skills=%s WHERE id=%s""",
                (data['full_name'], data['phone'], data['category'], data['skills'], session['user_id']))
    mysql.connection.commit()
    return jsonify({'message': 'updated'})

@app.route('/api/messages', methods=['POST'])
def send_message():
    if 'user_id' not in session:
        return jsonify({'message': 'unauthorized'}), 401
    data = request.get_json()
    cur = mysql.connection.cursor()
    cur.execute("INSERT INTO messages (sender_id,receiver_id,content) VALUES (%s,%s,%s)",
                (session['user_id'], data['receiver_id'], data['content']))
    mysql.connection.commit()
    return jsonify({'message': 'sent'})

@app.route('/api/messages/<int:user_id>', methods=['GET'])
def get_messages(user_id):
    if 'user_id' not in session:
        return jsonify({'message': 'unauthorized'}), 401
    cur = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cur.execute("""SELECT * FROM messages 
                   WHERE (sender_id=%s AND receiver_id=%s) 
                   OR (sender_id=%s AND receiver_id=%s) ORDER BY created_at ASC""",
                (session['user_id'], user_id, user_id, session['user_id']))
    return jsonify(cur.fetchall())

if __name__ == '__main__':
    app.run(debug=True)
