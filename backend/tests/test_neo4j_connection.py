from neo4j import GraphDatabase
import pytest

URI = "bolt://localhost:7687"
USER = "neo4j"
PASSWORD = "lyq20040513"

@pytest.fixture
def conn():
    driver = GraphDatabase.driver(URI, auth=(USER, PASSWORD))
    yield driver
    driver.close()

def test_connection(conn):
    conn.verify_connectivity()

def test_create_and_query(conn):
    with conn.session() as session:
        session.run("MATCH (n) DETACH DELETE n")
        session.run("""
            CREATE (alice:Person {name: 'Alice', age: 30, role: 'Developer'})
            CREATE (bob:Person {name: 'Bob', age: 25, role: 'Designer'})
            CREATE (alice)-[:WORKS_WITH]->(bob)
        """)
        result = session.run("MATCH (p:Person) RETURN count(p) AS count")
        assert result.single()["count"] == 2

def test_relationships(conn):
    with conn.session() as session:
        result = session.run("""
            MATCH (a:Person)-[:WORKS_WITH]->(b:Person)
            RETURN a.name AS p1, b.name AS p2
        """)
        records = list(result)
        assert len(records) > 0
