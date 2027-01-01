"""Groups and entries with real .kdbx files, without the interface."""

from datetime import date
from uuid import uuid4

import pytest
from helpers import names, read_file, root_of
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from features.entries import CreateEntry, EntriesOperations
from features.groups import CreateGroup, Group, GroupOperations
from features.groups.domain.groups_entities import is_valid_group_name

FEW = settings(
    max_examples=40,
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture, HealthCheck.too_slow],
)

# Text that a .kdbx file (XML) can keep, without spaces around, like the form leaves it.
xml_text = st.text(
    st.characters(codec="utf-8", exclude_categories=["Cc", "Cs", "Cn"]), max_size=60
)
odd_names = st.sampled_from(
    ["[red]", "[/red]", "a/b", "../x", "&amp;", "<a>", "日本 🔑"]
)
group_names = (xml_text | odd_names).map(str.strip).filter(bool)

trees = st.recursive(
    st.just([]),
    lambda inside: st.lists(st.tuples(group_names, inside), max_size=3),
    max_leaves=10,
)


def add_groups(parent: Group, tree: list, kp) -> None:
    for name, inside in tree:
        group = GroupOperations.create_new_group(CreateGroup(name, parent), kp)
        add_groups(group, inside, kp)


def as_tree(group: Group) -> list:
    return [(sub.name, as_tree(sub)) for sub in group.sub_groups]


@FEW
@given(tree=trees)
def test_groups_keep_their_name_and_position_after_saving(empty_template, tree):
    new_file = empty_template.with_name("tree.kdbx")
    kp = read_file(empty_template)
    add_groups(GroupOperations.get_root_group(kp), tree, kp)
    kp.save(str(new_file))

    assert as_tree(root_of(new_file)) == tree


@given(name=group_names)
def test_a_name_is_used_when_only_upper_case_changes(name):
    parent = Group(id=uuid4(), name="", sub_groups=[Group(id=uuid4(), name=name)])
    assert parent.has_sub_group(name)
    assert parent.has_sub_group(name.lower())


def test_two_ways_to_write_the_same_letter_are_the_same_name():
    one_character, letter_and_accent = "caf\u00e9", "cafe\u0301"
    parent = Group(
        id=uuid4(), name="", sub_groups=[Group(id=uuid4(), name=one_character)]
    )

    assert parent.has_sub_group(letter_and_accent)


def test_a_group_inside_a_deleted_parent_can_not_be_created(kp):
    parent = GroupOperations.create_new_group(
        CreateGroup("Old", GroupOperations.get_root_group(kp)), kp
    )
    GroupOperations.delete_group(parent, kp)

    with pytest.raises(ValueError):
        GroupOperations.create_new_group(CreateGroup("New", parent), kp)


def test_all_entries_counts_every_level_and_not_the_history(kp, empty_vault):
    group = kp.root_group
    for level in range(100):
        group = kp.add_group(group, f"level {level}")
        kp.add_entry(group, "old title", "user", "secret").save_history()
    kp.save()

    root = root_of(empty_vault)
    assert names(root.sub_groups) == ["level 0"]
    assert len(root.all_entries()) == 100


def test_the_text_of_an_entry_does_not_show_its_password(kp, empty_vault):
    """If the app fails, the error report of Textual prints the variables as text."""
    kp.add_entry(kp.root_group, "bank", "me", "made-up-secret")
    kp.save()

    assert "made-up-secret" not in repr(root_of(empty_vault).entries)


@pytest.mark.parametrize(
    "name", ["Mail", "日本", "👨\u200d👩\u200d👧", "a\tb", "x" * 255]
)
def test_normal_names_are_valid(name):
    assert is_valid_group_name(name)


def test_notes_are_not_shown_in_error_reports(kp, empty_vault):
    kp.add_entry(kp.root_group, "Title", "ana", "", notes="made-up-note")
    kp.save()
    assert "made-up-note" not in repr(root_of(empty_vault).entries)


@pytest.mark.parametrize("day", [date(1969, 7, 20), date(3500, 5, 5)])
def test_dates_that_windows_can_not_change_of_time_zone(kp, day):
    data = CreateEntry("Mail", "ana", "s3cret", "", "", kp.root_group.uuid, day)
    assert EntriesOperations.create_entry(data, kp).expires_on == day
