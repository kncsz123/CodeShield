from flask import Flask, request, make_response
from api.user_controller import user_bp
from api.file_controller import file_bp
from api.ai_programming_controller import ai_prog_bp
from api.vulnerability_controller import vuln_bp
import pymysql # 替换 sqlite3

app = Flask(__name__)

ALLOWED_ORIGINS = {
    'http://localhost:5173',
    'http://127.0.0.1:5173'
}


@app.before_request
def handle_preflight_request():
    if request.method == 'OPTIONS':
        response = make_response('', 204)
        origin = request.headers.get('Origin')
        if origin in ALLOWED_ORIGINS:
            response.headers['Access-Control-Allow-Origin'] = origin
        response.headers['Access-Control-Allow-Methods'] = 'GET, POST, PUT, PATCH, DELETE, OPTIONS'
        response.headers['Access-Control-Allow-Headers'] = 'Content-Type, Authorization'
        response.headers['Access-Control-Max-Age'] = '86400'
        return response
    return None


@app.after_request
def add_cors_headers(response):
    origin = request.headers.get('Origin')
    if origin in ALLOWED_ORIGINS:
        response.headers['Access-Control-Allow-Origin'] = origin
        response.headers['Vary'] = 'Origin'
    response.headers['Access-Control-Allow-Methods'] = 'GET, POST, PUT, PATCH, DELETE, OPTIONS'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type, Authorization'
    return response

# 注册蓝图
app.register_blueprint(user_bp, url_prefix='/UserManagement')
app.register_blueprint(file_bp, url_prefix='/FileManagement')
app.register_blueprint(ai_prog_bp, url_prefix='/AIPrograming')
app.register_blueprint(vuln_bp, url_prefix='/VulnerabilityDetection')

app.config['SECRET_KEY'] = 'lyq123'

def check_db_connection():
    """检查 MySQL 连接是否正常"""
    try:
        from utils.db_util import get_db_connection
        conn = get_db_connection()
        print("✅ 成功连接到 MySQL 数据库: code_shield")
        conn.close()
    except Exception as e:
        print(f"❌ 数据库连接失败: {e}")
        # 这里可以选择终止程序或抛出异常

if __name__ == '__main__':
    # 在项目启动前检查数据库连接
    check_db_connection()
    app.run(debug=True, port=5000, use_reloader=False)
