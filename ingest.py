import uuid
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer
from graph import driver, create_chunk_node


embedder = SentenceTransformer("all-MiniLM-L6-v2")


def ingest_pdf(file_path):
    try:
        reader = PdfReader(file_path)

        text_list = []
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text_list.append(page_text)

        if not text_list:
            raise ValueError("No text extracted from PDF")

        full_text = "\n".join(text_list)
        # Split into 500 char chunks (need to improved)
        chunks = [full_text[i:i+500] for i in range(0, len(full_text), 500)]

        if len(chunks) == 0:
            raise ValueError("Chunking failed — no chunks created")

        with driver.session() as session:
            for chunk in chunks:
                emb = embedder.encode(chunk).tolist()

                session.execute_write(
                    create_chunk_node,
                    "doc1",
                    str(uuid.uuid4()),
                    chunk,
                    emb
                )

        return len(chunks)

    except Exception as e:
        print("INGEST ERROR:", str(e))
        raise e