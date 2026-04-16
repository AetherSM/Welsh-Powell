import os
from flask import Flask, request, jsonify, render_template, session
import mysql.connector
from mysql.connector import Error
from datetime import datetime
from utils.algorithm import WelshPowell
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "stadium_secret_key")


def get_role_permissions(role):
    """根据角色返回可见权限列表"""
    if role == 'admin':
        return [
            "查看全部预约",
            "审核与确认预约",
            "执行 Welsh-Powell 智能分配",
            "查看图着色结果"
        ]
    return ["提交预约", "查看个人预约"]

# 数据库配置
db_config = {
    'host': os.getenv("DB_HOST", "localhost"),
    'user': os.getenv("DB_USER", "root"),
    'password': os.getenv("DB_PASSWORD", ""),
    'database': os.getenv("DB_NAME", "stadium_booking")
}

def get_db_connection():
    try:
        connection = mysql.connector.connect(**db_config)
        return connection
    except Error as e:
        print(f"Error connecting to MySQL: {e}")
        return None

# --- 路由开始 ---

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    username = data.get('username')
    password = data.get('password')
    
    conn = get_db_connection()
    if not conn: return jsonify({"error": "Database connection failed"}), 500
    
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM users WHERE username = %s AND password = %s", (username, password))
    user = cursor.fetchone()
    
    if user:
        session['user_id'] = user['id']
        session['username'] = user['username']
        session['role'] = user['role']
        return jsonify({
            "message": "Login successful",
            "user": {
                "id": user['id'],
                "username": user['username'],
                "role": user['role'],
                "permissions": get_role_permissions(user['role'])
            }
        })
    
    return jsonify({"error": "Invalid credentials"}), 401

@app.route('/api/register', methods=['POST'])
def register():
    data = request.json
    username = data.get('username')
    password = data.get('password')
    email = data.get('email', '')
    
    if not username or not password:
        return jsonify({"error": "Username and password are required"}), 400
        
    conn = get_db_connection()
    if not conn: return jsonify({"error": "Database connection failed"}), 500
    
    cursor = conn.cursor()
    try:
        # 检查用户名是否已存在
        cursor.execute("SELECT id FROM users WHERE username = %s", (username,))
        if cursor.fetchone():
            return jsonify({"error": "Username already exists"}), 409
            
        # 插入新用户 (默认角色为 user)
        cursor.execute("""
            INSERT INTO users (username, password, email, role) 
            VALUES (%s, %s, %s, 'user')
        """, (username, password, email))
        conn.commit()
        return jsonify({"message": "User registered successfully"})
    except Error as e:
        return jsonify({"error": f"Registration failed: {str(e)}"}), 500
    finally:
        cursor.close()
        conn.close()

@app.route('/api/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({"message": "Logged out"})

@app.route('/api/venues', methods=['GET'])
def get_venues():
    conn = get_db_connection()
    if not conn: return jsonify({"error": "Database connection failed"}), 500
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM venues")
    venues = cursor.fetchall()
    return jsonify(venues)

@app.route('/api/reserve', methods=['POST'])
def reserve():
    if 'user_id' not in session:
        return jsonify({"error": "Unauthorized"}), 401
    
    data = request.json
    venue_id = data.get('venue_id')
    start_time_str = data.get('start_time')
    end_time_str = data.get('end_time')
    
    # 转换为 datetime 对象进行比较
    try:
        start_time = datetime.fromisoformat(start_time_str.replace('Z', ''))
        end_time = datetime.fromisoformat(end_time_str.replace('Z', ''))
    except (ValueError, TypeError):
        return jsonify({"error": "Invalid time format"}), 400

    # 时间限制校验
    now = datetime.now()
    if start_time < now:
        return jsonify({"error": "预约开始时间不得早于当前时间"}), 400
    if end_time <= start_time:
        return jsonify({"error": "结束时间必须晚于开始时间"}), 400
    
    conn = get_db_connection()
    if not conn: return jsonify({"error": "Database connection failed"}), 500
    cursor = conn.cursor()
    
    # 基础冲突检测 (先到先得)
    cursor.execute("""
        SELECT * FROM reservations 
        WHERE venue_id = %s AND status = 'confirmed' 
        AND NOT (end_time <= %s OR start_time >= %s)
    """, (venue_id, start_time_str, end_time_str))
    
    if cursor.fetchone():
        return jsonify({"error": "Venue already booked for this time slot"}), 409
    
    cursor.execute("""
        INSERT INTO reservations (user_id, venue_id, start_time, end_time, status)
        VALUES (%s, %s, %s, %s, 'pending')
    """, (session['user_id'], venue_id, start_time, end_time))
    
    conn.commit()
    return jsonify({"message": "Reservation submitted and pending approval"})

@app.route('/api/reservations', methods=['GET'])
def get_reservations():
    if 'user_id' not in session:
        return jsonify({"error": "Unauthorized"}), 401
    
    conn = get_db_connection()
    if not conn: return jsonify({"error": "Database connection failed"}), 500
    cursor = conn.cursor(dictionary=True)
    
    if session['role'] == 'admin':
        cursor.execute("""
            SELECT r.*, u.username, v.name as venue_name 
            FROM reservations r
            JOIN users u ON r.user_id = u.id
            JOIN venues v ON r.venue_id = v.id
            ORDER BY r.start_time DESC
        """)
    else:
        cursor.execute("""
            SELECT r.*, v.name as venue_name 
            FROM reservations r
            JOIN venues v ON r.venue_id = v.id
            WHERE r.user_id = %s
            ORDER BY r.start_time DESC
        """, (session['user_id'],))
        
    return jsonify(cursor.fetchall())


@app.route('/api/me', methods=['GET'])
def get_current_user():
    if 'user_id' not in session:
        return jsonify({"user": None})

    return jsonify({
        "user": {
            "id": session['user_id'],
            "username": session.get('username'),
            "role": session.get('role'),
            "permissions": get_role_permissions(session.get('role'))
        }
    })

@app.route('/api/admin/auto-assign', methods=['POST'])
def auto_assign():
    """
    管理员调用此接口，使用 Welsh-Powell 算法自动分配场地。
    """
    if session.get('role') != 'admin':
        return jsonify({"error": "Forbidden"}), 403
        
    conn = get_db_connection()
    if not conn: return jsonify({"error": "Database connection failed"}), 500
    cursor = conn.cursor(dictionary=True)
    
    # 获取所有待审核的预约
    cursor.execute("SELECT * FROM reservations WHERE status = 'pending'")
    pending = cursor.fetchall()
    
    if not pending:
        return jsonify({
            "message": "No pending reservations",
            "assignment": {},
            "groups": [],
            "graph": {"nodes": 0, "edges": 0}
        })
    
    # 按场地类型分类处理
    # 为了简化演示，我们假设所有请求都在竞争同一个类型的可用资源
    # 在实际复杂场景中，可以根据 venue_type 分组
    
    wp = WelshPowell(pending)
    assignment = wp.color_graph()
    
    # 将着色结果（颜色ID）映射到具体的物理场地 ID
    # 这里只是演示逻辑，将分配结果更新到数据库
    updated_count = 0
    for req_id, color_id in assignment.items():
        # 这里逻辑可以更复杂：根据 color_id 匹配可用的 venue_id
        # 简单处理：直接确认该预约
        cursor.execute("UPDATE reservations SET status = 'confirmed' WHERE id = %s", (req_id,))
        updated_count += 1

    conn.commit()

    request_lookup = {req['id']: req for req in pending}
    grouped = {}
    for req_id, color_id in assignment.items():
        grouped.setdefault(color_id, []).append({
            "reservation_id": req_id,
            "venue_id": request_lookup[req_id]['venue_id'],
            "start_time": request_lookup[req_id]['start_time'],
            "end_time": request_lookup[req_id]['end_time']
        })

    color_groups = [
        {"color_id": color_id, "reservations": reservations}
        for color_id, reservations in sorted(grouped.items())
    ]
    edge_count = sum(len(neighbors) for neighbors in wp.adj_list.values()) // 2

    return jsonify({
        "message": f"Successfully auto-assigned and confirmed {updated_count} reservations using Welsh-Powell algorithm.",
        "assignment": assignment,
        "groups": color_groups,
        "graph": {
            "nodes": len(pending),
            "edges": edge_count
        }
    })

if __name__ == '__main__':
    app.run(debug=True, port=5000)
