from py2neo import Graph, Node, Relationship
import os
from dotenv import load_dotenv

load_dotenv()

# 连接 Neo4j
NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "password")
try:
    graph = Graph(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD), secure=False)
    graph.run("MATCH () RETURN 1 LIMIT 1")  # 尝试连接，测试连通性
    print("Neo4j connected successfully.")
except Exception as e:
    print(f"Failed to connect to Neo4j: {e}. Please ensure Neo4j is running and credentials are correct.")
    graph = None  # 连接失败时将 graph 设为 None


class Neo4jUtil:
    @staticmethod
    def _check_graph_connection():
        if graph is None:
            raise ConnectionError("Neo4j connection is not established. Please check Neo4j server and credentials.")

    @staticmethod
    def project_graph_exists(project_path):
        """判断 Neo4j 中是否已存在该项目的图谱节点。"""
        Neo4jUtil._check_graph_connection()
        query = "MATCH (n {project_path: $project_path}) RETURN count(n) AS count LIMIT 1"
        try:
            result = graph.run(query, project_path=project_path).data()
            return bool(result and result[0].get('count', 0) > 0)
        except Exception as e:
            print(f"Error checking Neo4j graph for project {project_path}: {e}")
            return False

    @staticmethod
    def clear_project_graph(project_path):
        """清除该项目的旧数据"""
        Neo4jUtil._check_graph_connection()
        query = "MATCH (n {project_path: $path}) DETACH DELETE n"
        try:
            graph.run(query, path=project_path)
            print(f"Cleared existing graph data for project: {project_path}")
            return True
        except Exception as e:
            print(f"Error clearing Neo4j graph for project {project_path}: {e}")
            return False

    @staticmethod
    def clear_file_graph(project_path, file_path):
        """清除指定文件在 Neo4j 中的旧图谱节点和关系。"""
        Neo4jUtil._check_graph_connection()
        query = """
        MATCH (f:File {project_path: $project_path, path: $file_path})
        OPTIONAL MATCH (f)-[:CONTAINS_CLASS|DEFINES_FUNCTION]->(n)
        DETACH DELETE f, n
        """
        try:
            graph.run(query, project_path=project_path, file_path=file_path)
            print(f"Cleared Neo4j graph for file: {file_path}")
            return True
        except Exception as e:
            print(f"Error clearing Neo4j graph for file {file_path}: {e}")
            return False

    @staticmethod
    def create_structure_node(project_path, file_path, structures):
        """
        在 Neo4j 中建立文件、类、函数、导入关系的图谱结构
        """
        Neo4jUtil._check_graph_connection()
        try:
            file_node = Node("File", name=os.path.basename(file_path), path=file_path, project_path=project_path)
            graph.merge(file_node, "File", "path")

            for imp in structures["imports"]:
                if imp["type"] == "from_import":
                    module_name = imp["module"]
                    module_node = Node("Module", name=module_name, project_path=project_path)
                    graph.merge(module_node, "Module", "name")
                    graph.merge(Relationship(file_node, "IMPORTS_FROM", module_node, statement=imp["statement"]))

            for cls_info in structures["classes"]:
                cls_name = cls_info["name"]
                cls_uid = f"{project_path}::{file_path}::{cls_name}"
                cls_node = Node("Class", uid=cls_uid, name=cls_name, path=file_path,
                                project_path=project_path,
                                start_point=cls_info["start_point"], end_point=cls_info["end_point"])
                graph.merge(cls_node, "Class", "uid")

                graph.merge(Relationship(file_node, "CONTAINS_CLASS", cls_node))

                for base_class in cls_info["bases"]:
                    base_uid = f"{project_path}::::{base_class}"
                    base_cls_node = Node("Class", uid=base_uid, name=base_class, project_path=project_path)
                    graph.merge(base_cls_node, "Class", "uid")
                    graph.merge(Relationship(cls_node, "INHERITS", base_cls_node))

            for func_info in structures["functions"]:
                func_name = func_info["name"]
                func_uid = f"{project_path}::{file_path}::{func_name}"
                func_node = Node("Function", uid=func_uid, name=func_name, path=file_path,
                                 project_path=project_path,
                                 params=func_info["params"],
                                 start_point=func_info["start_point"], end_point=func_info["end_point"])
                graph.merge(func_node, "Function", "uid")

                graph.merge(Relationship(file_node, "DEFINES_FUNCTION", func_node))

                # 如果是类的方法
                if func_info["class_name"]:
                    cls_node = graph.nodes.match("Class", name=func_info["class_name"], path=file_path,
                                                 project_path=project_path).first()
                    if cls_node:
                        graph.merge(Relationship(func_node, "BELONGS_TO_CLASS", cls_node))

                # 函数内部调用关系
                # 注意：这里的调用关系只是基于字符串匹配，非常粗略。
                # 实际生产中需要更复杂的静态分析（如作用域分析）来准确匹配被调用的函数节点。
                for call_target_name in func_info["calls"]:
                    # 尝试查找同项目下/同文件下是否有同名函数
                    called_func_nodes = graph.nodes.match("Function", name=call_target_name, project_path=project_path)
                    if called_func_nodes.exists():
                        # 只取第一个匹配项（可能不准确，但这是简单示例的限制）
                        called_func_node = called_func_nodes.first()
                        graph.merge(Relationship(func_node, "CALLS", called_func_node))
            return True
        except Exception as e:
            print(f"Error creating Neo4j nodes/relationships for {file_path}: {e}")
            return False

    @staticmethod
    def get_functions_in_file(file_path):
        """
        获取给定文件内部定义的所有函数/方法名称。
        """
        Neo4jUtil._check_graph_connection()
        query = """
        MATCH (f:File {path: $file_path})-[:DEFINES_FUNCTION]->(func:Function)
        RETURN func.name AS function_name, func.path AS file_path, func.params AS params, func.project_path AS project_path
        """
        try:
            return [record for record in graph.run(query, file_path=file_path)]
        except Exception as e:
            print(f"Error querying functions in file {file_path}: {e}")
            return []

    @staticmethod
    def get_callable_functions_in_project(project_path, current_file_path):
        """
        获取当前项目内可调用的函数/方法。
        这里暂时简化为获取项目内所有文件定义的所有函数。
        """
        Neo4jUtil._check_graph_connection()
        query = """
        MATCH (f:File {project_path: $project_path})-[:DEFINES_FUNCTION]->(func:Function)
        RETURN func.name AS function_name, func.path AS file_path, func.params AS params, func.project_path AS project_path
        """
        try:
            return [record for record in graph.run(query, project_path=project_path)]
        except Exception as e:
            print(f"Error querying callable functions in project {project_path}: {e}")
            return []

    @staticmethod
    def get_related_imports(file_path):
        """
        获取给定文件相关的导入语句
        """
        Neo4jUtil._check_graph_connection()
        query = """
        MATCH (f:File {path: $file_path})-[r:IMPORTS_FROM]->(m:Module)
        RETURN m.name AS module_name, r.statement AS import_statement
        """
        try:
            return [record for record in graph.run(query, file_path=file_path)]
        except Exception as e:
            print(f"Error querying imports for file {file_path}: {e}")
            return []

    @staticmethod
    def get_class_hierarchy(class_name, project_path):
        """
        获取指定类的继承链 (父类)
        """
        Neo4jUtil._check_graph_connection()
        query = """
        MATCH (c:Class {name: $class_name, project_path: $project_path})-[:INHERITS*]->(b:Class)
        RETURN DISTINCT b.name AS base_class_name
        """
        try:
            return [record['base_class_name'] for record in
                    graph.run(query, class_name=class_name, project_path=project_path)]
        except Exception as e:
            print(f"Error querying class hierarchy for {class_name}: {e}")
            return []

    @staticmethod
    def get_project_file_structure(project_path):
        """
        获取项目的整体文件结构 (文件及其包含的类和函数)。
        返回一个字典，键为文件路径，值为其包含的类和函数列表。
        """
        Neo4jUtil._check_graph_connection()
        query = """
        MATCH (f:File {project_path: $project_path})
        OPTIONAL MATCH (f)-[:CONTAINS_CLASS]->(c:Class)
        OPTIONAL MATCH (f)-[:DEFINES_FUNCTION]->(func:Function)
        RETURN f.path AS file_path, COLLECT(DISTINCT c.name) AS classes, COLLECT(DISTINCT func.name) AS functions
        """
        try:
            results = graph.run(query, project_path=project_path).data()
            structure = {}
            for record in results:
                file_path = record['file_path']
                # 过滤掉空值或None
                classes = [c for c in record['classes'] if c]
                functions = [f for f in record['functions'] if f]
                structure[file_path] = {'classes': classes, 'functions': functions}
            return structure
        except Exception as e:
            print(f"Error querying project file structure for {project_path}: {e}")
            return {}

    @staticmethod
    def get_function_call_relationships(project_path):
        """
        获取项目内函数间的调用关系。
        """
        Neo4jUtil._check_graph_connection()
        query = """
        MATCH (caller:Function {project_path: $project_path})-[r:CALLS]->(callee:Function {project_path: $project_path})
        RETURN caller.name AS caller_name, caller.path AS caller_file, callee.name AS callee_name, callee.path AS callee_file
        """
        try:
            return graph.run(query, project_path=project_path).data()
        except Exception as e:
            print(f"Error querying function call relationships for {project_path}: {e}")
            return []

    @staticmethod
    def get_file_related_function_calls(project_path, file_path):
        """
        只获取与当前文件相关的函数调用关系，避免全项目调用图查询造成单文件检测过慢。
        """
        Neo4jUtil._check_graph_connection()
        query = """
        MATCH (caller:Function {project_path: $project_path})-[r:CALLS]->(callee:Function {project_path: $project_path})
        WHERE caller.path = $file_path OR callee.path = $file_path
        RETURN caller.name AS caller_name,
               caller.path AS caller_file,
               callee.name AS callee_name,
               callee.path AS callee_file
        LIMIT 120
        """
        try:
            return graph.run(query, project_path=project_path, file_path=file_path).data()
        except Exception as e:
            print(f"Error querying file related function calls for {file_path}: {e}")
            return []

    @staticmethod
    def get_module_dependencies(project_path):
        """
        获取项目内文件的模块导入依赖关系。
        """
        Neo4jUtil._check_graph_connection()
        query = """
        MATCH (f:File {project_path: $project_path})-[r:IMPORTS_FROM]->(m:Module {project_path: $project_path})
        RETURN f.name AS file_name, f.path AS file_path, m.name AS module_name, r.statement AS import_statement
        """
        try:
            return graph.run(query, project_path=project_path).data()
        except Exception as e:
            print(f"Error querying module dependencies for {project_path}: {e}")
            return []
