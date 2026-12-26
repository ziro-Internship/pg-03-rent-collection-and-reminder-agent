from app.tools.knowledge_base import retrieve_documents


def test_retrieve_rent_policy():
    result = retrieve_documents("rent due date late fee")

    assert result["success"] is True
    assert result["result_count"] > 0
    assert any(
        item["source"] == "rent_policy.txt"
        for item in result["results"]
    )


def test_retrieve_payment_policy():
    result = retrieve_documents("verified payment receipt")

    assert result["success"] is True
    assert any(
        item["source"] == "payment_policy.txt"
        for item in result["results"]
    )


def test_retrieve_tenant_faq():
    result = retrieve_documents("how can I check my rent status")

    assert result["success"] is True


def test_empty_query():
    result = retrieve_documents("")

    assert result["success"] is False


def test_unknown_query():
    result = retrieve_documents("quantum spacecraft technology")

    assert result["success"] is False