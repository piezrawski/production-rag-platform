from scripts.seed_demo import DEMO_DOCUMENTS, DEMO_SOURCE_TYPE


def test_demo_seed_has_documents() -> None:
    assert DEMO_SOURCE_TYPE == "demo_seed"
    assert len(DEMO_DOCUMENTS) >= 3
    assert all(document["filename"].endswith(".txt") for document in DEMO_DOCUMENTS)
    assert all(document["content"] for document in DEMO_DOCUMENTS)
