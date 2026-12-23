"""Fake data to design the vault browser. Delete this file when the real vault is used."""

from pathlib import Path
from uuid import uuid4

from core.vault import ENCRYPTION
from core.vault.domain.vault_entities import Vault
from features.entries import Entry
from features.groups import Group

STRONG = "kV9#mTq2!xLw7Rz$"
FAIR = "Str0ng!pass1"
WEAK = "carlos1994"


def _entry(title: str, username: str, password: str, url: str) -> Entry:
    return Entry(id=uuid4(), title=title, username=username, password=password, url=url, notes="")


def _group(name: str, entries: list[Entry], sub_groups: list[Group] | None = None) -> Group:
    return Group(id=uuid4(), name=name, entries=entries, sub_groups=sub_groups or [])


PERSONAL = _group("Personal", [
    _entry("Gmail personal", "quiet.fern.27@gmail.com", STRONG, "mail.google.com"),
    _entry("Proton Mail", "velvet-orbit", STRONG, "mail.proton.me"),
    _entry("Amazon", "mossy.lantern", STRONG, "amazon.com"),
    _entry("Spotify", "tidal_kite_04", FAIR, "spotify.com"),
    _entry("Instagram", "hollow-pine-61", STRONG, "instagram.com"),
    _entry("Netflix", "amber.vesper", STRONG, "netflix.com"),
    _entry("Steam", "carlos1994", WEAK, "store.steampowered.com"),
    _entry("Reddit", "carlos1994", WEAK, "reddit.com"),
], sub_groups=[
    _group("Social networks", [
        _entry("Mastodon", "hollow-pine-61", STRONG, "mastodon.social"),
        _entry("LinkedIn", "quiet.fern.27@gmail.com", FAIR, "linkedin.com"),
    ], sub_groups=[
        _group("Old accounts", [
            _entry("Tumblr", "carlos1994", WEAK, "tumblr.com"),
        ]),
    ]),
    _group("Mail", [
        _entry("Outlook", "quiet.fern@example.com", STRONG, "outlook.com"),
    ]),
])

WORK = _group("Work", [
    _entry("GitHub", "quiet-fern", STRONG, "github.com"),
    _entry("Slack", "quiet.fern@example.com", STRONG, "slack.com"),
    _entry("Jira", "quiet.fern@example.com", FAIR, "example.atlassian.net"),
    _entry("Figma", "quiet.fern@example.com", STRONG, "figma.com"),
], sub_groups=[
    _group("Clients", [
        _entry("Client portal", "quiet-fern", STRONG, "portal.example.com"),
    ]),
])

BANKS = _group("Banks", [
    _entry("Main bank", "20481337", STRONG, "bank.example.com"),
    _entry("PayPal", "quiet.fern.27@gmail.com", FAIR, "paypal.com"),
], sub_groups=[
    _group("Cards", [
        _entry("Credit card", "20481337", STRONG, "cards.example.com"),
    ]),
])

SERVERS = _group("Servers", [
    _entry("Production", "deploy", STRONG, "prod.example.com"),
    _entry("Staging", "deploy", FAIR, "staging.example.com"),
    _entry("Home NAS", "admin", WEAK, "nas.local"),
])

MOCK_VAULT = Vault(
    path=Path("personal.kdbx"),
    name="personal",
    encryption=ENCRYPTION.CHA_CHA_20,
    root=Group(id=uuid4(), name="Root", sub_groups=[PERSONAL, WORK, BANKS, SERVERS]),
)
