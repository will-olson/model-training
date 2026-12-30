from model_training.guided import filtered_recipes, menu
from tests.conftest import build_test_service


def test_tiers_survive_recipe_loading_and_filter_quick_menu(tmp_path):
    service, _ = build_test_service(tmp_path)
    spec = service.registry.get("sql-query")
    assert {preset.tier for preset in spec.presets} == {"quick", "pilot"}
    quick = filtered_recipes(service, model="qwen-small", workflow="sql-query", size="quick")
    assert [preset.id for item in quick for preset in item.presets] == ["qwen-small-sql-query-quick"]
    pilot = filtered_recipes(service, model="qwen-small", workflow="sql-query", size="pilot")
    assert [preset.id for item in pilot for preset in item.presets] == ["qwen-small-sql-query-pilot"]
    visible = [job["id"] for model in menu(service) for job in model["jobs"]]
    assert "qwen-small-sql-query-quick" in visible
    assert "qwen-small-sql-query-pilot" not in visible
