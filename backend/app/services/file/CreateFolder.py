import os
from flask import jsonify

def create_folder_service(path):
    """
    创建文件夹。
    如果文件夹已存在，则不会报错，直接返回成功。
    """
    try:
        os.makedirs(path, exist_ok=True) # exist_ok=True 避免已存在时抛出异常
        return jsonify({'code': 200, 'msg': f'文件夹 "{os.path.basename(path)}" 创建成功'}), 200
    except Exception as e:
        return jsonify({'code': 400, 'msg': f'文件夹创建失败: {str(e)}'}), 400

