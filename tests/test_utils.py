from pathlib import Path
from unicodedata import normalize

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from shared.utils import generate_password, password_strength, short_path
from shared.utils.password_strength import WORDS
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


@given(st.text())
@settings(max_examples=300, deadline=None)
def test_a_random_end_makes_any_password_very_strong(password):
    assert password_strength(password + generate_password(25)) == 5


@given(st.text(max_size=5))
@settings(max_examples=300, deadline=None)
def test_a_short_password_is_always_weak(password):
    assert password_strength(password) <= 2


@given(st.text(min_size=1, max_size=30), st.integers(2, 20))
@settings(max_examples=300, deadline=None)
def test_repeating_a_password_helps_very_little(password, times):
    assert password_strength(password * times) <= password_strength(password) + 1


@given(st.sampled_from(WORDS), st.randoms(), st.integers(0, 999))
@settings(max_examples=300, deadline=None)
def test_a_disguised_word_is_weak(word, random, number):
    """Like `P4sSw0rd12`."""
    disguises = {"a": "aA4@", "e": "eE3", "i": "iI1!", "o": "oO0", "s": "sS5$"}
    letters = [random.choice(disguises.get(x, x + x.upper())) for x in word]
    assert password_strength("".join(letters) + str(number)) <= 2


@given(st.sampled_from(WORDS), st.sampled_from("-._ /"), st.integers(1950, 2029))
@settings(max_examples=300, deadline=None)
def test_the_usual_tricks_do_not_make_a_word_strong(word, separator, year):
    text = f"{word.title()}{year}"
    for trick in (
        separator.join(text),
        "".join(char * 2 for char in text),
        text + text[::-1],
        f"{word}15{separator}08{separator}{year}",
    ):
        assert password_strength(trick) <= 2


@given(st.text(st.characters(max_codepoint=0x24F)))
@settings(max_examples=300, deadline=None)
def test_the_way_to_write_the_accents_changes_nothing(password):
    one, two = normalize("NFC", password), normalize("NFD", password)
    assert password_strength(two) == password_strength(one)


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
