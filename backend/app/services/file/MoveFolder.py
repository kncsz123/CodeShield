import shutil
import os
from flask import jsonify


def move_folder_service(src, dst):
    """
    移动文件夹。
    如果目标路径已存在同名文件夹，可能会导致合并或覆盖，具体行为取决于shutil.move。
    """
    try:
        if not os.path.exists(src):
            return jsonify({'code': 404, 'msg': f'源文件夹 "{os.path.basename(src)}" 不存在'}), 404
        if not os.path.isdir(src):
            return jsonify({'code': 400, 'msg': f'源路径 "{os.path.basename(src)}" 不是文件夹'}), 400

        # 确保目标文件夹的父目录存在
        os.makedirs(os.path.dirname(dst), exist_ok=True)

        shutil.move(src, dst)
        return jsonify(
            {'code': 200, 'msg': f'文件夹 "{os.path.basename(src)}" 移动到 "{os.path.basename(dst)}" 成功'}), 200
    except Exception as e:
        return jsonify({'code': 400, 'msg': f'文件夹移动失败: {str(e)}'}), 400

