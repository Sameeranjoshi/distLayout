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
