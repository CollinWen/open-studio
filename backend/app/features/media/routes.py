"""
Media endpoints:

  POST /api/media    upload one image, video or write-up (the owner), or one picture
                     or video (an assistant, on its run token); returns its URL

The returned URL becomes one item in an entry's media list. Pictures and
videos are stored untouched (integrations/media_storage.py); a write-up
(.html) is made safe first, and the answer says what was removed
(media/service.py). An assistant's upload counts as one of its writes and
must really be the picture or video its name says (media/upload_check.py);
in a sandbox, `studio-upload <file>` sends it (sandbox/bin/).
"""

from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile

from app.auth.viewer import Viewer, check_can_write, current_viewer
from app.features.media import service
from app.features.media.upload_check import check_assistant_upload
from app.integrations.media_storage import WRITEUP_EXTENSION, save_media_file

router = APIRouter(prefix="/media", tags=["media"])


@router.post("")
async def upload_media(file: UploadFile, viewer: Viewer = Depends(current_viewer)) -> dict[str, str | list[str]]:
    check_can_write(viewer)
    name = file.filename or ""
    content = await file.read()
    try:
        if viewer.is_assistant:
            check_assistant_upload(name, content)
        elif Path(name).suffix.lower() == WRITEUP_EXTENSION:
            stored = service.store_writeup(content.decode("utf-8", errors="replace"))
            return {"url": stored.url, "removed": stored.removed}
        return {"url": save_media_file(name, content)}
    except ValueError as error:  # UploadRefusedError among them
        raise HTTPException(status_code=400, detail=str(error))
