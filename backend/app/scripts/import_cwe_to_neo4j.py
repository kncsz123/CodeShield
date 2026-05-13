"""
导入 MITRE CWE XML 到 Neo4j。

用法：
1. 下载并解压 CWE XML：
   https://cwe.mitre.org/data/xml/cwec_latest.xml.zip

2. 运行：
   python backend/app/scripts/import_cwe_to_neo4j.py --xml D:/CodeShield/data/cwec_latest.xml

3. 可选指定 Neo4j：
   python backend/app/scripts/import_cwe_to_neo4j.py --xml D:/CodeShield/data/cwec_latest.xml --uri bolt://localhost:7687 --user neo4j --password 123456

说明：
CWE 是全局标准知识库，不需要 project_path。
项目代码节点可以继续带 project_path，CWE 节点用 :CWE 标签单独区分。
"""

import argparse
import os
import xml.etree.ElementTree as ET
from py2neo import Graph


DEFAULT_URI = os.getenv('NEO4J_URI', 'bolt://localhost:7687')
DEFAULT_USER = os.getenv('NEO4J_USER', 'neo4j')
DEFAULT_PASSWORD = os.getenv('NEO4J_PASSWORD', 'lyq20040513')


def _strip_namespace(tag):
    if '}' in tag:
        return tag.split('}', 1)[1]
    return tag


def _children_by_name(node, name):
    return [child for child in list(node) if _strip_namespace(child.tag) == name]


def _first_child(node, name):
    children = _children_by_name(node, name)
    return children[0] if children else None


def _text(node, default=''):
    if node is None or node.text is None:
        return default
    return node.text.strip()


def _find_all_weaknesses(root):
    return [node for node in root.iter() if _strip_namespace(node.tag) == 'Weakness']


def _get_related_parent_ids(weakness):
    parent_ids = []
    related_weaknesses = _first_child(weakness, 'Related_Weaknesses')
    if related_weaknesses is None:
        return parent_ids

    for related in _children_by_name(related_weaknesses, 'Related_Weakness'):
        nature = related.attrib.get('Nature')
        cwe_id = related.attrib.get('CWE_ID')
        if nature == 'ChildOf' and cwe_id:
            parent_ids.append(f'CWE-{cwe_id}')
    return parent_ids


def _get_description(weakness):
    description = _text(_first_child(weakness, 'Description'))
    extended = _text(_first_child(weakness, 'Extended_Description'))
    if extended:
        return f'{description}\n{extended}'.strip()
    return description


def parse_cwe_xml(xml_path):
    tree = ET.parse(xml_path)
    root = tree.getroot()

    cwe_nodes = []
    parent_edges = []

    for weakness in _find_all_weaknesses(root):
        raw_id = weakness.attrib.get('ID')
        if not raw_id:
            continue

        cwe_id = f'CWE-{raw_id}'
        name = weakness.attrib.get('Name', '')
        abstraction = weakness.attrib.get('Abstraction', '')
        status = weakness.attrib.get('Status', '')
        description = _get_description(weakness)

        cwe_nodes.append({
            'id': cwe_id,
            'name': name,
            'description': description,
            'abstraction': abstraction,
            'status': status
        })

        for parent_id in _get_related_parent_ids(weakness):
            parent_edges.append({
                'child_id': cwe_id,
                'parent_id': parent_id
            })

    return cwe_nodes, parent_edges


def create_constraints(graph):
    graph.run('CREATE CONSTRAINT cwe_id_unique IF NOT EXISTS FOR (c:CWE) REQUIRE c.id IS UNIQUE')


def import_cwe_nodes(graph, cwe_nodes, batch_size=500):
    query = """
    UNWIND $rows AS row
    MERGE (c:CWE {id: row.id})
    SET c.name = row.name,
        c.description = row.description,
        c.abstraction = row.abstraction,
        c.status = row.status,
        c.source = 'MITRE CWE'
    """
    for i in range(0, len(cwe_nodes), batch_size):
        graph.run(query, rows=cwe_nodes[i:i + batch_size])
        print(f'已导入 CWE 节点: {min(i + batch_size, len(cwe_nodes))}/{len(cwe_nodes)}')


def import_parent_edges(graph, parent_edges, batch_size=1000):
    query = """
    UNWIND $rows AS row
    MATCH (child:CWE {id: row.child_id})
    MATCH (parent:CWE {id: row.parent_id})
    MERGE (child)-[:HAS_PARENT]->(parent)
    """
    for i in range(0, len(parent_edges), batch_size):
        graph.run(query, rows=parent_edges[i:i + batch_size])
        print(f'已导入 HAS_PARENT 关系: {min(i + batch_size, len(parent_edges))}/{len(parent_edges)}')


def main():
    parser = argparse.ArgumentParser(description='Import MITRE CWE XML into Neo4j')
    parser.add_argument('--xml', required=True, help='CWE XML 文件路径，例如 D:/CodeShield/data/cwec_latest.xml')
    parser.add_argument('--uri', default=DEFAULT_URI, help='Neo4j bolt 地址，默认读取 NEO4J_URI 或 bolt://localhost:7687')
    parser.add_argument('--user', default=DEFAULT_USER, help='Neo4j 用户名，默认读取 NEO4J_USER 或 neo4j')
    parser.add_argument('--password', default=DEFAULT_PASSWORD, help='Neo4j 密码，默认读取 NEO4J_PASSWORD 或 123456')
    args = parser.parse_args()

    if not os.path.isfile(args.xml):
        raise FileNotFoundError(f'CWE XML 文件不存在: {args.xml}')

    print('开始解析 CWE XML...')
    cwe_nodes, parent_edges = parse_cwe_xml(args.xml)
    print(f'解析完成：CWE 节点 {len(cwe_nodes)} 个，HAS_PARENT 关系 {len(parent_edges)} 条')

    print('连接 Neo4j...')
    graph = Graph(args.uri, auth=(args.user, args.password))
    create_constraints(graph)

    print('开始导入 CWE 节点...')
    import_cwe_nodes(graph, cwe_nodes)

    print('开始导入 HAS_PARENT 关系...')
    import_parent_edges(graph, parent_edges)

    print('导入完成。')
    print('示例查询：MATCH (c:CWE {id:"CWE-89"})-[:HAS_PARENT*1..5]->(p:CWE) RETURN c,p')


if __name__ == '__main__':
    main()
