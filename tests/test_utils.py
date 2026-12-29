from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from shared.utils import generate_password, password_strength, short_path
from shared.utils.password_utils import SYMBOLS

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


@given(length=st.integers(4, 200))
def test_generated_passwords_have_all_the_kinds_of_characters(length):
    password = generate_password(length)

    assert len(password) == length
    assert any(char.islower() for char in password)
    assert any(char.isupper() for char in password)
    assert any(char.isdigit() for char in password)
    assert any(char in SYMBOLS for char in password)


def test_generated_passwords_are_different_and_very_strong():
    passwords = {generate_password() for _ in range(1000)}

    assert len(passwords) == 1000
    assert {password_strength(password) for password in passwords} == {5}


def test_a_password_too_short_for_all_the_kinds_is_refused():
    with pytest.raises(ValueError):
        generate_password(3)
