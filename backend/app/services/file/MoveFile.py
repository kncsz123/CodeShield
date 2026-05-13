import shutil
from flask import jsonify

def move_file_service(src, dst):
    """移动文件或文件夹"""
    try:
        shutil.move(src, dst)
        return jsonify({'code': 200, 'msg': '移动成功'}), 200
    except Exception as e:
        return jsonify({'code': 400, 'msg': str(e)}), 400
