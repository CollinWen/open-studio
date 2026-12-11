"""
Tests for action picks: an action not named is off; only picks of add-ons the
assistant has, and only on or ask, are kept; a lead's picks bound what it gives.
"""

from app.features.addons.action_picks import kept_picks, pick_for, picks_wider_than


def test_an_action_not_named_is_off():
    picks = {"gmail": {"GMAIL_SEND_EMAIL": "ask"}}
    assert pick_for(picks, "gmail", "GMAIL_SEND_EMAIL") == "ask"
    assert pick_for(picks, "gmail", "GMAIL_DELETE_EMAIL") == "off"
    assert pick_for(picks, "exa", "EXA_SEARCH") == "off"


def test_only_picks_of_its_add_ons_are_kept():
    picks = {"gmail": {"A": "on", "B": "off"}, "gone": {"C": "on"}, "exa": {"D": "off"}}
    assert kept_picks(["gmail", "exa"], picks) == {"gmail": {"A": "on"}}


def test_a_lead_gives_no_action_more_than_its_own_pick():
    lead = {"gmail": {"FETCH": "on", "SEND": "ask"}}
    assert picks_wider_than({"gmail": {"FETCH": "on", "SEND": "ask"}}, lead) == []
    assert picks_wider_than({"gmail": {"SEND": "on", "DELETE": "ask"}}, lead) == ["gmail DELETE", "gmail SEND"]
