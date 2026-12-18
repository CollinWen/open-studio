"""
Add-on service: the owner defining, changing and removing add-ons (each
starts with a guide written from its kind's template) and looking through a
Composio add-on's tools, the built-in ones every studio has (the
sandbox's own tools: web, code, github, browser; sandbox_addons.py), and checking the add-on names
an assistant is given (each defined, at most one per Composio service).
Removing an add-on takes it off every assistant (assistants/service.py).

Used by addons/routes.py, addons/connections.py (keeping an add-on's
account), assistants/service.py (checking names) and runs/service.py (a run's
add-ons, for its sandbox). Assistants calling an add-on's tools: relay.py.
"""

from sqlmodel import Session, select

from app.features.addons.guide_templates import write_default_guide
from app.features.addons.models import Addon
from app.features.addons.sandbox_addons import SANDBOX_SERVICES
from app.features.addons.schemas import AddonCreate, AddonOut, AddonUpdate, CatalogTool
from app.features.assistants import service as assistants_service
from app.integrations import composio_client
from app.integrations.composio_client import ComposioError

# The sandbox's own tools, as add-ons every studio has from the start.
BUILT_IN = SANDBOX_SERVICES


class AddonExistsError(Exception):
    """An add-on with this name is already there."""


class AddonNotAllowedError(Exception):
    """Not something this add-on allows (removing a built-in one, a sandbox one's catalog)."""


class CatalogUnavailableError(Exception):
    """Composio isn't set up or couldn't be reached."""


class UnknownAddonsError(Exception):
    def __init__(self, names: list[str]):
        self.names = names
        super().__init__(f"No such add-ons: {', '.join(names)} (the studio's add-ons page lists them)")


class AddonsClashError(Exception):
    """Two Composio add-ons of the same service for one assistant: their tools have the same names,
    so no call could say which account it means."""


def list_addons(db: Session) -> list[Addon]:
    """Built-in ones first, then by name."""
    addons = db.exec(select(Addon)).all()
    return sorted(addons, key=lambda addon: (addon.name not in BUILT_IN, addon.name))


def get_addon(db: Session, name: str) -> Addon | None:
    return db.get(Addon, name)


def find_addons(db: Session, names: list[str]) -> list[Addon]:
    """These add-ons in this order, leaving out any since removed."""
    found = (db.get(Addon, name) for name in dict.fromkeys(names))
    return [addon for addon in found if addon is not None]


def check_addon_names(db: Session, names: list[str]) -> None:
    """Every add-on an assistant is given must be defined, and at most one per Composio service."""
    unknown = [name for name in dict.fromkeys(names) if db.get(Addon, name) is None]
    if unknown:
        raise UnknownAddonsError(unknown)
    first_of: dict[str, str] = {}
    for addon in find_addons(db, names):
        if addon.kind != "composio":
            continue
        if addon.service in first_of:
            raise AddonsClashError(
                f"{first_of[addon.service]} and {addon.name} are both {addon.service}: an assistant can have one "
                "add-on per service, since their tools have the same names"
            )
        first_of[addon.service] = addon.name


def describe_addon(addon: Addon) -> AddonOut:
    return AddonOut(**addon.model_dump(), built_in=addon.name in BUILT_IN)


def create_addon(db: Session, data: AddonCreate) -> Addon:
    if db.get(Addon, data.name) is not None:
        raise AddonExistsError(f"Add-on {data.name} already exists")
    guide = data.guide if data.guide is not None else write_default_guide(data.kind, data.service)
    addon = Addon(name=data.name, kind=data.kind, service=data.service, guide=guide, repositories=list(dict.fromkeys(data.repositories)))
    return _save(db, addon)


def update_addon(db: Session, addon: Addon, changes: AddonUpdate) -> Addon:
    """Its guide and, for a github add-on, its repositories: only those sent."""
    if changes.guide is not None:
        addon.guide = changes.guide
    if changes.repositories is not None:
        if (addon.kind, addon.service) != ("sandbox", "github"):
            raise AddonNotAllowedError("Only a github add-on of the sandbox names repositories")
        addon.repositories = list(dict.fromkeys(changes.repositories))
    return _save(db, addon)


def set_account(db: Session, addon: Addon, account: str) -> Addon:
    addon.account = account
    return _save(db, addon)


def remove_addon(db: Session, addon: Addon) -> None:
    """Forget it, and take it off every assistant, so an add-on later given the same name starts
    with none; their runs go on without it."""
    if addon.name in BUILT_IN:
        raise AddonNotAllowedError("Built-in add-ons stay: take them off assistants instead")
    assistants_service.drop_addon(db, addon.name)
    db.delete(addon)
    db.commit()


def list_catalog(addon: Addon, query: str = "") -> list[CatalogTool]:
    """Every tool of a Composio add-on's toolkit, with Composio's hint of what each does."""
    if addon.kind != "composio":
        raise AddonNotAllowedError("Only Composio add-ons have a catalog of tools")
    try:
        items = composio_client.list_toolkit_tools(addon.service, query)
    except ComposioError as error:
        raise CatalogUnavailableError(str(error)) from error
    return [
        CatalogTool(tool=item["slug"], name=item.get("name", ""), description=item.get("description", ""), tags=item.get("tags") or [])
        for item in items
    ]


def ensure_builtin_addons(db: Session) -> None:
    """Make the sandbox's own add-ons (web, code, github, browser) if they're missing (on startup)."""
    for service in BUILT_IN:
        if db.get(Addon, service) is None:
            db.add(Addon(name=service, kind="sandbox", service=service, guide=write_default_guide("sandbox", service)))
    db.commit()


def _save(db: Session, addon: Addon) -> Addon:
    db.add(addon)
    db.commit()
    db.refresh(addon)
    return addon
