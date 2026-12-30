from datetime import date
from typing import ClassVar
from uuid import UUID

from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import Horizontal, VerticalScroll
from textual.content import Content
from textual.widgets import Button, Static

from features.groups import Group
from shared.components import (
    ActionButton,
    Dropdown,
    Field,
    Panel,
    PasswordBox,
    Section,
    StrengthMeter,
    TextBox,
    TextInput,
)
from shared.errors import FormError
from shared.utils import (
    generate_password,
    has_control_characters,
    password_strength,
    time_ago,
    visible_text,
)

from ...domain.entries_entities import MAX_TEXT_LENGTH, Entry

MAIN_LEVEL = "Main level"


class EntryForm(VerticalScroll, can_focus=False):
    """Dumb component: the box with all the data of an entry, to create it or to edit it.

    The windows read what is written with its properties, and handle the buttons
    `#cancel` and `#save`.
    """

    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("ctrl+g", "generator", "Generate", key_display="^g", priority=True),
        Binding(
            "ctrl+a", "anonymous_username", "Anonymous", key_display="^a", priority=True
        ),
        Binding(
            "ctrl+r", "toggle_password", "Show / hide", key_display="^r", priority=True
        ),
    ]

    DEFAULT_CSS = """
    EntryForm {
        width: 88;
        max-width: 100%;
        height: auto;
        max-height: 100%;
        scrollbar-size-vertical: 1;

        & > Panel > .panel--body {
            padding: 1 3 0 3;
        }
        & > Panel > .panel--body, & > Panel > .panel--subtitle {
            background: $bg-modal;
        }
        & Field {
            margin: 0;
        }
        & .row {
            height: auto;
        }
        & .row > TextInput, & #title-field {
            width: 1fr;
        }
        & .row > ActionButton, & #group-field {
            margin-left: 1;
        }
        & #group-field {
            width: 40%;
            max-width: 32;
        }
        & #notes {
            height: 5;
        }
        & Section {
            margin: 1 0 0 0;
        }
        & #form-footer {
            height: auto;
            margin-top: 1;
            border-top: solid $line-divider;
        }
        & #footnote {
            width: 1fr;
            height: 3;
            content-align: left middle;
            color: $fg-muted;
            text-wrap: nowrap;
            text-overflow: ellipsis;
        }
        & #save {
            margin-left: 2;
        }
    }
    """

    def __init__(
        self,
        title: str,
        save_label: str,
        root_group: Group,
        group: Group | None = None,
        entry: Entry | None = None,
        **kwargs,
    ) -> None:
        """`group` is the one chosen at the start. `entry` is the one you are editing.

        The main level is only for an entry that is already there, or if there are no groups.
        """
        super().__init__(**kwargs)
        self._title = title
        self._save_label = save_label
        self._root_group = root_group
        self._group = group or next(iter(root_group.sub_groups), root_group)
        self._entry = entry
        self._first_texts: dict[str, str] = {}
        self._first_notes = ""
        self._group_names: dict[UUID, str] = {}
        if self._group.id == root_group.id:
            self._group_names[root_group.id] = MAIN_LEVEL
        self._add_group_names(root_group)

    def compose(self) -> ComposeResult:
        entry = self._entry
        expires_on = entry.expires_on if entry else None

        with Panel(title=self._title, subtitle="q exit", accent=True):
            with Horizontal(classes="row"):
                with Field("Title", id="title-field"):
                    yield TextInput(
                        entry.title if entry else "", id="title", select_on_focus=False
                    )
                with Field("Group", id="group-field"):
                    yield Dropdown(
                        [(Content(name), id) for id, name in self._group_names.items()],
                        value=self._group.id,
                        allow_blank=False,
                        id="group",
                    )

            with Field("Username", id="username-field"), Horizontal(classes="row"):
                yield TextInput(
                    entry.username if entry else "",
                    placeholder="username or email",
                    id="username",
                    select_on_focus=False,
                )
                yield ActionButton("↻ anonymous", id="anonymous", small=True)

            with Field("Password", id="password-field"):
                with Horizontal(classes="row"):
                    yield PasswordBox(
                        entry.password if entry else "",
                        id="password",
                        password=True,
                        select_on_focus=False,
                    )
                    yield ActionButton("show", id="show-password", small=True)
                    yield ActionButton(
                        "↻ generate",
                        id="generate",
                        small=True,
                        when_pressed=self.action_generator,
                    )
                yield StrengthMeter(id="strength")

            with Field("URL"):
                yield TextInput(
                    entry.url if entry else "",
                    placeholder="https://",
                    id="url",
                    select_on_focus=False,
                )

            with Field("Notes"):
                yield TextBox(
                    entry.notes if entry else "",
                    placeholder="notes, recovery codes…",
                    id="notes",
                )

            with (
                Section(title="Advanced [$fg-muted]· expiry[/]", id="advanced"),
                Field("Expires on", id="expires-field"),
            ):
                yield TextInput(
                    expires_on.isoformat() if expires_on else "",
                    placeholder="YYYY-MM-DD",
                    id="expires",
                    select_on_focus=False,
                )

            with Horizontal(id="form-footer"):
                yield Static(id="footnote")
                yield ActionButton("Cancel", id="cancel", small=True)
                yield ActionButton(
                    self._save_label, variant="primary", id="save", small=True
                )

    def on_mount(self) -> None:
        if self._entry is not None:
            self._first_notes = self.query_one("#notes", TextBox).text
            self._first_texts = self._texts()
        self._update_hints()

    # ── What is written ──────────────────────────────────────────

    @property
    def entry_title(self) -> str:
        return self.query_one("#title", TextInput).value.strip()

    @property
    def group_id(self) -> UUID:
        return self.query_one("#group", Dropdown).value  # pyright: ignore[reportReturnType]

    @property
    def username(self) -> str:
        return self.query_one("#username", TextInput).value.strip()

    @username.setter
    def username(self, username: str) -> None:
        self.query_one("#username", TextInput).value = username

    @property
    def password(self) -> str:
        return self.query_one("#password", PasswordBox).value

    @password.setter
    def password(self, password: str) -> None:
        """With the cursor at the end: what is typed next doesn't go in the middle."""
        box = self.query_one("#password", PasswordBox)
        box.value = password
        box.cursor_position = len(password)

    @property
    def url(self) -> str:
        return self.query_one("#url", TextInput).value.strip()

    @property
    def notes(self) -> str:
        """The box can write the end of the lines in another way: that is not a change."""
        text = self.query_one("#notes", TextBox).text
        if self._entry is not None and text == self._first_notes:
            return self._entry.notes
        return text

    @property
    def expires_on(self) -> date | None:
        """None if it never expires, or if the date is wrong: see `has_wrong_date`."""
        try:
            return date.fromisoformat(self._written_date)
        except ValueError:
            return None

    @property
    def has_wrong_date(self) -> bool:
        return self._written_date != "" and self.expires_on is None

    @property
    def _written_date(self) -> str:
        return self.query_one("#expires", TextInput).value.strip()

    def check_data(self) -> None:
        """Raise a `FormError` with the first problem in what is written.

        What the entry already had is fine: another program could write it.
        """
        had_title = self._entry is None or visible_text(self._entry.title) != ""
        if had_title and not visible_text(self.entry_title):
            raise FormError("Write a title for the entry.")

        for name, text in self._texts().items():
            if text == self._first_texts.get(name):
                continue
            if has_control_characters(text):
                raise FormError(f"There are characters that can't be used: {name}.")
            if len(text) > MAX_TEXT_LENGTH:
                raise FormError(f"This text is too long: {name}.")

        try:
            self._check_date()
        except FormError:
            self.query_one("#advanced", Section).collapsed = False  # to see the date
            raise

    def _texts(self) -> dict[str, str]:
        return {
            "title": self.entry_title,
            "username": self.username,
            "password": self.password,
            "URL": self.url,
            "notes": self.notes,
        }

    def _check_date(self) -> None:
        if self.has_wrong_date:
            raise FormError("Write the expiry date like 2027-01-31.")

        old_date = self._entry.expires_on if self._entry else None
        if self.expires_on is None or self.expires_on == old_date:
            return
        if self.expires_on.year == date.max.year:
            raise FormError("Leave the expiry date empty if it never expires.")
        if self.expires_on <= date.today():
            raise FormError("The expiry date has to be after today.")

    # ── Buttons and shortcuts ──────────────────────────────────────────

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "anonymous":
            self.action_anonymous_username()
        elif event.button.id == "show-password":
            self.action_toggle_password()

    def action_anonymous_username(self) -> None:
        # TODO: write a made-up username with `self.username = ...`
        self.notify("Anonymous username: not available yet.", severity="warning")

    def action_generator(self) -> None:
        """`^g` is the generator in the whole app. Here it fills the password."""
        if not (self.is_attached and self.screen.is_active):  # just saved or closed
            return
        self.password = generate_password()
        self.notify("New password generated.")

    def action_toggle_password(self) -> None:
        box = self.query_one("#password", PasswordBox)
        box.password = not box.password
        self.query_one("#show-password", ActionButton).label = (
            "show" if box.password else "hide"
        )

    # ── Hints ──────────────────────────────────────────

    def on_input_changed(self) -> None:
        self._update_hints()

    def on_select_changed(self) -> None:
        self._update_hints()

    def _update_hints(self) -> None:
        self._update_username_hint()

        meter = self.query_one("#strength", StrengthMeter)
        meter.level = password_strength(self.password)
        meter.detail = f"{len(self.password)} chars" if self.password else ""

        expires_field = self.query_one("#expires-field", Field)
        if self.has_wrong_date:
            expires_field.set_hint("✗ write it like 2027-01-31", "error")
        else:
            expires_field.set_hint("empty if it never expires")

        self.query_one("#footnote", Static).update(self._footnote())

    def _update_username_hint(self) -> None:
        field = self.query_one("#username-field", Field)
        times_used = sum(
            entry.username == self.username
            for entry in self._root_group.all_entries()
            if self._entry is None or entry.id != self._entry.id
        )
        if not self.username:
            field.set_hint("use ↻ anonymous to not repeat usernames")
        elif times_used:
            entries = "entry" if times_used == 1 else "entries"
            field.set_hint(f"used in {times_used} more {entries}", "warning")
        else:
            field.set_hint("✓ not used in other entries", "success")

    def _footnote(self) -> Content:
        if self._entry is None:
            group_name = self._group_names[self.group_id]
            return Content.assemble("will be saved in ", (group_name, "$fg-secondary"))
        if self._entry.modified_at is None:
            return Content("")
        return Content(f"modified {time_ago(self._entry.modified_at)}")

    def _add_group_names(self, parent: Group, path: str = "") -> None:
        """All the groups inside `parent`, with their path: "Personal / Mail"."""
        for group in parent.sub_groups:
            self._group_names[group.id] = path + group.name
            self._add_group_names(group, f"{path}{group.name} / ")
