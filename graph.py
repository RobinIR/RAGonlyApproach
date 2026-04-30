from neo4j import GraphDatabase
from config import *
import traceback

try:
    driver = GraphDatabase.driver(
        NEO4J_URI,
        auth=(NEO4J_USER, NEO4J_PASSWORD)
    )
    print("✅ Connected to Neo4j")
except Exception as e:
    print("❌ Neo4j connection failed:", str(e))
    driver = None


# ---------------------------
# CREATE CHUNK NODE
# ---------------------------
def create_chunk_node(tx, doc_id, chunk_id, text, embedding):
    try:
        tx.run("""
        MERGE (d:Document {id: $doc_id})
        CREATE (c:Chunk {
            id: $chunk_id,
            text: $text,
            embedding: $embedding
        })
        CREATE (d)-[:HAS_CHUNK]->(c)
        """, doc_id=doc_id, chunk_id=chunk_id, text=text, embedding=embedding)

    except Exception as e:
        print("❌ CYPHER CREATE ERROR:", traceback.format_exc())
        raise e


# ---------------------------
# VECTOR SEARCH
# ---------------------------
def vector_search(query_embedding, k=4):
    try:
        if driver is None:
            raise ValueError("Neo4j driver not initialized")

        with driver.session() as session:
            result = session.run("""
            CALL db.index.vector.queryNodes('vector', $k, $embedding)
            YIELD node, score
            RETURN node.text AS text, score
            ORDER BY score DESC
            """, embedding=query_embedding, k=k)

            records = [r["text"] for r in result]

            if not records:
                print("⚠️ No vector results found")

            return records

    except Exception as e:
        print("❌ VECTOR SEARCH ERROR:", traceback.format_exc())
        return []  # fallback


# ---------------------------
# GRAPH EXPANSION
# ---------------------------
def expand_graph_context(text):
    try:
        if driver is None:
            raise ValueError("Neo4j driver not initialized")

        with driver.session() as session:
            result = session.run("""
            MATCH (c:Chunk)
            WHERE c.text CONTAINS $text
            MATCH (c)<-[:HAS_CHUNK]-(d)-[:HAS_CHUNK]->(other:Chunk)
            RETURN other.text AS context
            LIMIT 5
            """, text=text[:100])  # prevent long match issues

            records = [r["context"] for r in result]

            if not records:
                print("⚠️ No graph expansion results")

            return records

    except Exception as e:
        print("❌ GRAPH EXPANSION ERROR:", traceback.format_exc())
        return []