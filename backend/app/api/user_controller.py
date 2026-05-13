from flask import Blueprint, request, jsonify
from services.user.Register import register_service
from services.user.Login import login_service

user_bp = Blueprint('user', __name__)

@user_bp.route('/Register', methods=['POST'])
def register():
    try:
        data = request.json
        username = data.get('username')
        password = data.get('password')
        return register_service(username, password)
    except Exception as e:
        return jsonify({'code': 500, 'msg': str(e)}), 500

@user_bp.route('/Login', methods=['POST'])
def login():
    try:
        data = request.json
        username = data.get('username')
        password = data.get('password')
        return login_service(username, password)
    except Exception as e:
        return jsonify({'code': 500, 'msg': str(e)}), 500
