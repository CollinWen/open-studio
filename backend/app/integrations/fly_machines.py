"""
Fly Machines client: starts one machine in a Fly app from an image, with
some environment variables, set to destroy itself when its program exits
and never to restart; destroys one; and gives the address of its page on fly.io. The app's own Fly secrets are given to the machine
by Fly, so keys set there never pass through here.

Knows nothing about runs or assistants: runs/launcher.py decides what to start.
Starting a machine is never retried, so one call can't start two.
"""

import ssl

import httpx
import truststore

from app.config import settings

TIMEOUT_SECONDS = 30
DASHBOARD_URL = "https://fly.io"

_ssl_context = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)


class FlyMachinesError(Exception):
    """Fly isn't set up, couldn't be reached, or refused."""


def is_configured() -> bool:
    return bool(settings.fly_api_token and settings.sandbox_fly_app)


def dashboard_url(app: str, machine_id: str = "") -> str:
    """The page on fly.io for an app, or for one of its machines; both lead to its logs."""
    return f"{DASHBOARD_URL}/apps/{app}" + (f"/machines/{machine_id}" if machine_id else "")


def start_machine(app: str, image: str, env: dict[str, str], name: str, memory_mb: int, region: str = "") -> str:
    """Start a machine that runs the image once and is destroyed after; returns its id."""
    if not is_configured():
        raise FlyMachinesError("Set FLY_API_TOKEN and SANDBOX_FLY_APP to start sandboxes")
    body = {
        "name": name,
        "config": {
            "image": image,
            "env": env,
            "auto_destroy": True,
            "restart": {"policy": "no"},
            "guest": {"cpu_kind": "shared", "cpus": 1, "memory_mb": memory_mb},
        },
        **({"region": region} if region else {}),
    }
    try:
        response = httpx.post(
            f"{settings.fly_machines_url}/apps/{app}/machines",
            json=body,
            headers={"Authorization": f"Bearer {settings.fly_api_token}"},
            timeout=TIMEOUT_SECONDS,
            verify=_ssl_context,
        )
    except httpx.HTTPError as error:
        raise FlyMachinesError(f"Couldn't reach Fly: {error}") from error
    if response.status_code >= 400:
        raise FlyMachinesError(f"Fly said {response.status_code}: {response.text[:300]}")
    return response.json().get("id", "")


def destroy_machine(app: str, machine_id: str) -> None:
    """Stop and remove a machine. One that's already gone counts as done."""
    if not is_configured():
        raise FlyMachinesError("Set FLY_API_TOKEN and SANDBOX_FLY_APP to stop sandboxes")
    try:
        response = httpx.delete(
            f"{settings.fly_machines_url}/apps/{app}/machines/{machine_id}",
            params={"force": "true"},
            headers={"Authorization": f"Bearer {settings.fly_api_token}"},
            timeout=TIMEOUT_SECONDS,
            verify=_ssl_context,
        )
    except httpx.HTTPError as error:
        raise FlyMachinesError(f"Couldn't reach Fly: {error}") from error
    if response.status_code >= 400 and response.status_code != 404:
        raise FlyMachinesError(f"Fly said {response.status_code}: {response.text[:300]}")
