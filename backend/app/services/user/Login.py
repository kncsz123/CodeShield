import hashlib
from flask import jsonify
from utils.auth import encode_auth_token
# 引入数据库连接工具 (根据你的实际路径调整)
from utils.db_util import get_db_connection


def login_service(username, password):
    # 密码加密
    hashed_pw = hashlib.sha256(password.encode()).hexdigest()

    # 初始化连接变量
    conn = None
    try:
        # 1. 获取 MySQL 连接
        conn = get_db_connection()

        # 2. 建议使用 with 语句管理 cursor（用完自动销毁）
        with conn.cursor() as cur:
            # 3. 注意：MySQL 的参数占位符是 %s，而不是 ?
            sql = "SELECT id FROM `user` WHERE username=%s AND password=%s"
            cur.execute(sql, (username, hashed_pw))

            # 获取单条记录
            user = cur.fetchone()

            if user:
                # 4. 注意：因为配置了 DictCursor，结果是字典。需改为 user['id']
                token = encode_auth_token(user['id'])
                return jsonify({'code': 200, 'msg': '登录成功', 'token': token}), 200

        # 找不到用户
        return jsonify({'code': 401, 'msg': '用户名或密码错误'}), 401

    except Exception as e:
        # 添加异常捕获，防止数据库报错导致 Flask 崩溃
        print(f"数据库查询异常: {e}")
        return jsonify({'code': 500, 'msg': '服务器内部错误'}), 500

    finally:
        # 5. 确保在任何情况下都会释放数据库连接
        if conn and conn.open:
            conn.close()
