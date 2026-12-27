from pathlib import Path

from hypothesis import given, settings
from hypothesis import strategies as st

from shared.utils import password_strength, short_path

NAMES = st.text(
    st.characters(exclude_categories=["Cs"], exclude_characters="\0/"), min_size=1
)


@given(st.booleans(), st.lists(NAMES, max_size=5))
@settings(max_examples=300, deadline=None)
def test_short_path_can_be_turned_back(in_home, parts):
    path = (Path.home() if in_home else Path("/")).joinpath(*parts)
    assert Path(short_path(path)).expanduser() == path


def test_folder_that_starts_like_home_is_not_shortened(home):
    neighbour = home.with_name(home.name + "2")
    assert short_path(neighbour) == str(neighbour)


@given(st.text())
@settings(max_examples=300, deadline=None)
def test_password_strength_is_from_0_to_5(password):
    strength = password_strength(password)
    assert 0 <= strength <= 5
    assert (strength == 0) == (password == "")


@given(st.text(), st.text())
@settings(max_examples=300, deadline=None)
def test_a_longer_password_is_never_weaker(password, extra):
    assert password_strength(password + extra) >= password_strength(password)
