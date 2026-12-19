"""
Entry point for the backend. Creates the app (and the home board and the
built-in add-ons, if missing), registers every feature's routes under /api, serves the assistant
server (MCP) at /mcp, keeps the run clock going (schedule triggers), and serves uploaded images under /media when they are
stored on disk (local development; production uses R2). Replies, the
assistant server's included, are sent gzipped to any client that accepts it
(the studio's lists shrink about six times).

Run with:  uvicorn app.main:app --reload   (from the backend/ folder)
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.staticfiles import StaticFiles
from sqlmodel import Session

from app.assistant_server.server import mount_assistant_server, run_assistant_server
from app.config import settings
from app.database import create_tables, engine
from app.auth.routes import router as auth_router
from app.features.addons import service as addons_service
from app.features.addons.routes import router as addons_router
from app.features.addons.routes import tools_router as addon_tools_router
from app.features.assistants.routes import router as assistants_router
from app.features.assistants.trigger_routes import router as assistant_triggers_router
from app.features.boards import service as boards_service
from app.features.boards.routes import router as boards_router
from app.features.capture.routes import router as capture_router
from app.features.comments.routes import router as comments_router
from app.features.entries.routes import router as entries_router
from app.features.entry_links.routes import router as entry_links_router
from app.features.media.routes import router as media_router
from app.features.model_settings.routes import router as model_settings_router
from app.features.related.routes import router as related_router
from app.features.runs.run_clock import run_clock
from app.features.runs.routes import router as runs_router
from app.features.search.routes import router as search_router
from app.features.skills.routes import router as skills_router
from app.features.tags.routes import router as tags_router
from app.features.texting.routes import router as texting_router



@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """While the app runs: the assistant server (MCP) and the run clock (schedules, stopping sandboxes)."""
    async with run_assistant_server(app), run_clock():
        yield


app = FastAPI(title="Open Studio", lifespan=lifespan)

# Starlette leaves small replies, streamed ones (text/event-stream), partial ones (media ranges),
# and pictures and video uncompressed.
app.add_middleware(GZipMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.frontend_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

create_tables()
with Session(engine) as db:
    boards_service.ensure_home_board(db)
    addons_service.ensure_builtin_addons(db)

app.include_router(entries_router, prefix="/api")
app.include_router(related_router, prefix="/api")
app.include_router(tags_router, prefix="/api")
app.include_router(media_router, prefix="/api")
app.include_router(capture_router, prefix="/api")
app.include_router(search_router, prefix="/api")
app.include_router(boards_router, prefix="/api")
app.include_router(entry_links_router, prefix="/api")
app.include_router(assistants_router, prefix="/api")
app.include_router(assistant_triggers_router, prefix="/api")
app.include_router(comments_router, prefix="/api")
app.include_router(runs_router, prefix="/api")
app.include_router(skills_router, prefix="/api")
app.include_router(addons_router, prefix="/api")
app.include_router(addon_tools_router, prefix="/api")
app.include_router(model_settings_router, prefix="/api")
app.include_router(texting_router, prefix="/api")
app.include_router(auth_router, prefix="/api")
mount_assistant_server(app)

settings.media_dir.mkdir(parents=True, exist_ok=True)
app.mount("/media", StaticFiles(directory=settings.media_dir), name="media")
