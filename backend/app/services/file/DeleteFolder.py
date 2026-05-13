import os
import shutil # 导入 shutil 模块用于删除非空目录
from flask import jsonify

def delete_folder_service(path):
    """
    删除指定路径的文件夹及其内容。
    """
    try:
        if not os.path.exists(path):
            return jsonify({'code': 404, 'msg': '文件夹不存在'}), 404
        if not os.path.isdir(path):
            return jsonify({'code': 400, 'msg': '指定路径不是文件夹'}), 400

        shutil.rmtree(path) # rmtree 可以递归删除非空目录
        return jsonify({'code': 200, 'msg': f'文件夹 "{os.path.basename(path)}" 及其内容删除成功'}), 200
    except Exception as e:
        return jsonify({'code': 400, 'msg': f'文件夹删除失败: {str(e)}'}), 400

