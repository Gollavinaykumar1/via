from backend.core.hierarchy import get_active_structure, get_full_chart


def test_active_structure_includes_every_selected_valid_department():
    selected = ["backend", "frontend", "security", "finance", "presentation"]

    structure = get_active_structure(selected)

    assert structure["CEO"]["active_departments"] == selected
    assert list(structure["departments"]) == selected
    assert structure["departments"]["frontend"]["reports_to"] == "CEO"
    assert structure["departments"]["finance"]["reports_to"] == "CEO"


def test_full_chart_contains_all_departments_selected_by_ceo():
    chart = get_full_chart()

    expected = {
        "backend", "frontend", "security", "devops", "ai_research",
        "architecture", "hr", "finance", "marketing", "presentation",
    }
    assert expected.issubset(chart)
    assert set(chart["CEO"]["manages"]) == expected
