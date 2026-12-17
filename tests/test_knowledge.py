from apps.db import get_conn
from apps.knowledge import retrieve


def test_retrieve_returns_ranked_results(seeded_db):
    results = retrieve("temporary decline retry policy", k=3)
    assert 0 < len(results) <= 3
    scores = [r["score"] for r in results]
    assert scores == sorted(scores, reverse=True)


def test_retrieve_finds_the_relevant_policy(seeded_db):
    top = retrieve("temporary failure network error bank timeout retry")[0]
    assert "emporary" in top["title"] or "retry" in top["content"].lower()


def test_retrieve_on_empty_knowledge_base(seeded_db):
    c = get_conn()
    c.execute("DELETE FROM knowledge")
    c.commit()
    c.close()
    assert retrieve("anything") == []
