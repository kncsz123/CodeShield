import os
import jwt
import datetime
from functools import wraps
from flask import request, jsonify
from dotenv import load_dotenv

load_dotenv()

SECRET_KEY = os.getenv("JWT_SECRET_KEY", "codeshield-default-jwt-secret-key-change-me-32bytes")

def encode_auth_token(user_id):
    """生成Token"""
    payload = {
        'exp': datetime.datetime.utcnow() + datetime.timedelta(days=30),
        'iat': datetime.datetime.utcnow(),
        'sub': str(user_id)
    }
    return jwt.encode(payload, SECRET_KEY, algorithm='HS256')

def token_required(f):
    """JWT校验装饰器"""
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization')
        if not token:
            return jsonify({'code': 401, 'msg': 'Token is missing'}), 401
        try:
            if token.startswith("Bearer "):
                token = token.split(" ", 1)[1]
            data = jwt.decode(token, SECRET_KEY, algorithms=['HS256'])
            current_user_id = int(data['sub'])
        except Exception as e:
            return jsonify({'code': 401, 'msg': 'Token is invalid'}), 401
        return f(current_user_id, *args, **kwargs)
    return decorated

