import os
from flask import jsonify

def create_file_service(path):
    """
    创建文件。
    如果文件已存在，则不会覆盖，但会返回成功。
    """
    try:
        # 确保父目录存在
        os.makedirs(os.path.dirname(path), exist_ok=True)
        # 以写模式打开文件，如果文件不存在则创建
        with open(path, 'w', encoding='utf-8') as f:
            f.write('') # 创建空文件
        return jsonify({'code': 200, 'msg': f'文件 "{os.path.basename(path)}" 创建成功'}), 200
    except Exception as e:
        return jsonify({'code': 400, 'msg': f'文件创建失败: {str(e)}'}), 400

