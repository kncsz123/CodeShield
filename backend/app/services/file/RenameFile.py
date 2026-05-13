import os
from flask import jsonify

def rename_file_service(old_path, new_name):
    """重命名文件/文件夹"""
    try:
        directory = os.path.dirname(old_path)
        new_path = os.path.join(directory, new_name)
        os.rename(old_path, new_path)
        return jsonify({'code': 200, 'msg': '重命名成功'}), 200
    except Exception as e:
        return jsonify({'code': 400, 'msg': str(e)}), 400
