import tkinter as tk
from tkinter import filedialog
from flask import Blueprint, request, jsonify
from utils.auth import token_required
from services.file.FileTraversal import traversal_service
from services.file.ReadFile import read_service
from services.file.CreateFile import create_file_service
from services.file.CreateFolder import create_folder_service
from services.file.DeleteFile import delete_file_service
from services.file.DeleteFolder import delete_folder_service
from services.file.MoveFile import move_file_service
from services.file.SaveFile import save_file_service
from services.file.RenameFile import rename_file_service

file_bp = Blueprint('file', __name__)


def _request_data():
    return request.get_json(silent=True) or {}


def _get_param(name):
    data = _request_data()
    return data.get(name) or request.args.get(name)
def _open_dialog(dialog_type):
    root = tk.Tk()
    root.withdraw()
    root.attributes('-topmost', True)
    try:
        if dialog_type == 'folder':
            path = filedialog.askdirectory(title='选择文件夹')
        elif dialog_type == 'open_file':
            path = filedialog.askopenfilename(title='选择文件')
        elif dialog_type == 'save_file':
            path = filedialog.asksaveasfilename(title='创建文件', defaultextension='.txt')
        elif dialog_type == 'create_folder_parent':
            path = filedialog.askdirectory(title='选择新文件夹的父目录')
        else:
            path = ''
    finally:
        root.destroy()
    return path.replace('\\', '/') if path else ''


@file_bp.route('/SelectFolderPath', methods=['GET', 'POST'])
@token_required
def select_folder_path(current_user):
    path = _open_dialog('folder')
    if not path:
        return jsonify({'code': 400, 'msg': '未选择文件夹'}), 400
    return jsonify({'code': 200, 'msg': '选择文件夹成功', 'path': path}), 200


@file_bp.route('/SelectFilePath', methods=['GET', 'POST'])
@token_required
def select_file_path(current_user):
    path = _open_dialog('open_file')
    if not path:
        return jsonify({'code': 400, 'msg': '未选择文件'}), 400
    return jsonify({'code': 200, 'msg': '选择文件成功', 'path': path}), 200


@file_bp.route('/SelectCreateFilePath', methods=['GET', 'POST'])
@token_required
def select_create_file_path(current_user):
    path = _open_dialog('save_file')
    if not path:
        return jsonify({'code': 400, 'msg': '未选择文件路径'}), 400
    return jsonify({'code': 200, 'msg': '选择文件路径成功', 'path': path}), 200


@file_bp.route('/SelectCreateFolderParent', methods=['GET', 'POST'])
@token_required
def select_create_folder_parent(current_user):
    path = _open_dialog('create_folder_parent')
    if not path:
        return jsonify({'code': 400, 'msg': '未选择父文件夹'}), 400
    return jsonify({'code': 200, 'msg': '选择父文件夹成功', 'path': path}), 200


@file_bp.route('/FileTraversal', methods=['GET', 'POST'])
@token_required
def file_traversal(current_user):
    try:
        path = _get_param('path')
        return traversal_service(path)
    except Exception as e:
        return jsonify({'code': 500, 'msg': str(e)}), 500


@file_bp.route('/ReadFile', methods=['GET', 'POST'])
@token_required
def read_file(current_user):
    try:
        path = _get_param('path')
        return read_service(path)
    except Exception as e:
        return jsonify({'code': 500, 'msg': str(e)}), 500


@file_bp.route('/CreateFile', methods=['POST'])
@token_required
def create_file(current_user):
    try:
        path = _get_param('path')
        return create_file_service(path)
    except Exception as e:
        return jsonify({'code': 500, 'msg': str(e)}), 500


@file_bp.route('/CreateFolder', methods=['POST'])
@token_required
def create_folder(current_user):
    try:
        path = _get_param('path')
        return create_folder_service(path)
    except Exception as e:
        return jsonify({'code': 500, 'msg': str(e)}), 500


@file_bp.route('/DeleteFile', methods=['DELETE', 'POST'])
@token_required
def delete_file(current_user):
    try:
        path = _get_param('path')
        return delete_file_service(path)
    except Exception as e:
        return jsonify({'code': 500, 'msg': str(e)}), 500


@file_bp.route('/DeleteFolder', methods=['DELETE', 'POST'])
@token_required
def delete_folder(current_user):
    try:
        path = _get_param('path')
        return delete_folder_service(path)
    except Exception as e:
        return jsonify({'code': 500, 'msg': str(e)}), 500


@file_bp.route('/MoveFile', methods=['PUT', 'PATCH', 'POST'])
@token_required
def move_file(current_user):
    try:
        src = _get_param('src')
        dst = _get_param('dst')
        return move_file_service(src, dst)
    except Exception as e:
        return jsonify({'code': 500, 'msg': str(e)}), 500


@file_bp.route('/SaveFile', methods=['PUT', 'PATCH', 'POST'])
@token_required
def save_file(current_user):
    try:
        data = _request_data()
        path = data.get('path') or request.args.get('path')
        content = data.get('content')
        return save_file_service(path, content)
    except Exception as e:
        return jsonify({'code': 500, 'msg': str(e)}), 500


@file_bp.route('/RenameFile', methods=['PATCH', 'PUT', 'POST'])
@token_required
def rename_file(current_user):
    try:
        old_path = _get_param('old_path')
        new_name = _get_param('new_name')
        return rename_file_service(old_path, new_name)
    except Exception as e:
        return jsonify({'code': 500, 'msg': str(e)}), 500

