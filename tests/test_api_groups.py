"""``API_GROUPS`` classifies every public name exactly once."""

import distlayout


def test_every_public_name_is_in_exactly_one_group():
    grouped = []
    for names in distlayout.API_GROUPS.values():
        grouped.extend(names)
    assert sorted(grouped) == sorted(distlayout.__all__)
    assert len(grouped) == len(set(grouped))


def test_every_received_type_says_what_returns_it():
    assert set(distlayout.API_RETURNED_BY) == set(distlayout.API_GROUPS["receive"])


def test_listed_members_exist():
    import dataclasses
    import inspect

    for name, members in distlayout.API_MEMBERS.items():
        obj = getattr(distlayout, name)
        fields = []
        if dataclasses.is_dataclass(obj):
            fields = [f.name for f in dataclasses.fields(obj)]
        for member in members:
            assert hasattr(obj, member) or member in fields, f"{name}.{member} does not exist"


def test_every_class_in_call_and_receive_lists_its_members():
    import inspect

    for role in ("call", "receive"):
        for name in distlayout.API_GROUPS[role]:
            if inspect.isclass(getattr(distlayout, name)):
                assert name in distlayout.API_MEMBERS, f"{name} has no API_MEMBERS entry"
