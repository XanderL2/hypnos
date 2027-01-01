import json

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from core.app_data import AppData, AppDataOperations

FUZZ = settings(
    max_examples=300,
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture, HealthCheck.too_slow],
)

ANY_JSON = st.recursive(
    st.none() | st.booleans() | st.integers() | st.floats() | st.text(),
    lambda inner: st.lists(inner) | st.dictionaries(st.text(), inner),
    max_leaves=10,
)
ALMOST_GOOD_JSON = st.fixed_dictionaries(
    {
        "preferences": ANY_JSON
        | st.fixed_dictionaries({"theme": st.just("nord") | ANY_JSON}),
        "recent_vaults": ANY_JSON
        | st.lists(
            st.fixed_dictionaries(
                {"path": ANY_JSON, "last_opened": ANY_JSON, "entries": ANY_JSON}
            )
        ),
    }
)


@given(content=st.binary())
@FUZZ
def test_random_bytes_give_usable_data(content, app_data_file):
    app_data_file.write_bytes(content)
    assert isinstance(AppDataOperations.read_data_from_json(), AppData)


@given(raw_data=ANY_JSON | ALMOST_GOOD_JSON)
@FUZZ
def test_json_with_the_wrong_shape_gives_usable_data(raw_data, app_data_file):
    app_data_file.write_text(json.dumps(raw_data), encoding="utf-8")
    assert isinstance(AppDataOperations.read_data_from_json(), AppData)


@pytest.mark.parametrize(
    "content",
    ["", "\ufeff{}", "9" * 5000, "[" * 200_000],
    ids=["empty", "with BOM", "huge number", "deep nesting"],
)
def test_strange_files_give_default_data(content, app_data_file):
    app_data_file.write_text(content, encoding="utf-8")
    assert AppDataOperations.read_data_from_json() == AppData()
