import hashlib
import pymysql
from flask import jsonify
from utils.db_util import get_db_connection


def register_service(username, password):
    if not username or not password:
        return jsonify({'code': 400, 'msg': '参数缺失'}), 400

    # 密码加盐哈希
    hashed_pw = hashlib.sha256(password.encode()).hexdigest()

    conn = None
    try:
        conn = get_db_connection()
        with conn.cursor() as cur:
            # 占位符从 ? 改为 %s
            cur.execute("INSERT INTO `user` (username, password) VALUES (%s, %s)", (username, hashed_pw))
        conn.commit()
        return jsonify({'code': 200, 'msg': '注册成功'}), 200

    except pymysql.err.IntegrityError:
        # 捕获唯一键冲突（用户名已存在）
        return jsonify({'code': 400, 'msg': '用户名已存在'}), 400

    except Exception as e:
        print(f"数据库异常: {e}")
        return jsonify({'code': 500, 'msg': '服务器内部错误'}), 500

    finally:
        if conn and conn.open:
            conn.close()
