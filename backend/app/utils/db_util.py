import os
import pymysql
from pymysql.cursors import DictCursor
from dotenv import load_dotenv

# 加载配置文件
load_dotenv()

def _truncate_utf8(value, max_bytes):
    if value is None:
        return None
    encoded = str(value).encode('utf-8')
    if len(encoded) <= max_bytes:
        return value
    return encoded[:max_bytes].decode('utf-8', errors='ignore')


class DBUtil:
    @staticmethod
    def query(sql, args=None):
        return execute_query(sql, args)

    @staticmethod
    def update(sql, args=None):
        return execute_update(sql, args)

    @staticmethod
    def save_ai_chat_record(user_id, project_path, question, answer, code_context=None):
        sql = """
        INSERT INTO ai_chat (user_id, project_path, question, answer, code_context)
        VALUES (%s, %s, %s, %s, %s)
        """
        safe_code_context = _truncate_utf8(code_context, 60000)
        return execute_update(sql, (user_id, project_path, question, answer, safe_code_context))

    @staticmethod
    def get_ai_chat_records(user_id, project_path):
        sql = """
        SELECT id, question, answer, created_at
        FROM ai_chat
        WHERE user_id = %s AND project_path = %s
        ORDER BY created_at DESC, id DESC
        """
        return execute_query(sql, (user_id, project_path))

def get_db_connection():
    """获取 MySQL 数据库连接"""
    return pymysql.connect(
        host=os.getenv('DB_HOST'),
        port=int(os.getenv('DB_PORT')),
        user=os.getenv('DB_USER'),
        password=os.getenv('DB_PASSWORD'),
        database=os.getenv('DB_NAME'),
        charset=os.getenv('DB_CHARSET'),
        cursorclass=DictCursor  # 返回结果为字典格式，更方便
    )

def execute_query(sql, args=None):
    """通用的查询执行方法"""
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(sql, args)
            result = cursor.fetchall()
            return result
    finally:
        conn.close()

def execute_update(sql, args=None):
    """通用的增删改执行方法"""
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(sql, args)
            conn.commit()
            return cursor.rowcount
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()
