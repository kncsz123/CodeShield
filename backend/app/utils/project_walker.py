import os


class ProjectWalker:
    @staticmethod
    def get_code_files(project_path, extensions=None):
        """
        递归遍历项目路径下的所有代码文件。
        :param project_path: 项目根目录
        :param extensions: 包含的后缀名列表，默认为常见的代码文件后缀
        :return: 生成器，每次返回一个文件的完整路径
        """
        if extensions is None:
            extensions = ('.py', '.js', '.java', '.c', '.cpp', '.h', '.go', '.ts', '.jsx', '.tsx')  # 常见代码文件

        if not os.path.isdir(project_path):
            raise ValueError(f"项目路径 '{project_path}' 不是一个有效的目录。")

        for root, dirs, files in os.walk(project_path):
            # 排除常见的非代码目录
            dirs[:] = [d for d in dirs if d not in ['.git', '__pycache__', 'node_modules', '.venv', 'venv']]

            for file in files:
                if file.lower().endswith(extensions):
                    yield os.path.join(root, file)

