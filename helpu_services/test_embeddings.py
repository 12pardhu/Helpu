from types import SimpleNamespace
from helpu_services.embeddings import cosine_similarity
from helpu_services.retrieval import rank_embedded

def test_cosine_similarity():
    assert cosine_similarity([1,0],[1,0]) == 1.0
    assert cosine_similarity([1,0],[0,1]) == 0.0

def test_embedded_chunks_are_ranked_by_similarity():
    rows=[
        SimpleNamespace(document_id=1,filename="a.txt",chunk_index=0,content="unrelated",embedding="[0, 1]"),
        SimpleNamespace(document_id=2,filename="b.txt",chunk_index=0,content="relevant",embedding="[1, 0]"),
    ]
    ranked=rank_embedded(rows,[1,0],limit=1)
    assert ranked[0]["filename"]=="b.txt"
