import os
from typing import Tuple

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import HTMLResponse, Response

from app.merge import merge_zip_bytes

app = FastAPI(title="Genspark Slide Merger")

MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "50"))


def _read_upload_with_limit(upload: UploadFile, limit_mb: int) -> Tuple[bytes, int]:
    limit = limit_mb * 1024 * 1024
    total = 0
    chunks = []
    while True:
        chunk = upload.file.read(1024 * 1024)
        if not chunk:
            break
        total += len(chunk)
        if total > limit:
            raise HTTPException(status_code=413, detail="Upload too large")
        chunks.append(chunk)
    return b"".join(chunks), total


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    return """
<!doctype html>
<html lang=\"en\">
<head>
  <meta charset=\"utf-8\">
  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">
  <title>Genspark Slide Merger</title>
  <style>
    body { font-family: "Segoe UI", system-ui, sans-serif; background: #0f172a; color: #f8fafc; margin: 0; }
    .container { max-width: 720px; margin: 48px auto; padding: 24px; background: #111827; border-radius: 16px; }
    h1 { margin-top: 0; }
    .dropzone { border: 2px dashed #38bdf8; border-radius: 12px; padding: 32px; text-align: center; background: rgba(56,189,248,0.1); }
    .dropzone.dragover { background: rgba(56,189,248,0.2); }
    button { background: #38bdf8; border: none; color: #0f172a; padding: 10px 18px; border-radius: 8px; font-weight: 600; cursor: pointer; }
    .status { margin-top: 16px; }
    a { color: #38bdf8; }
  </style>
</head>
<body>
  <div class=\"container\">
    <h1>Genspark Slide Merger</h1>
    <p>Upload your Genspark HTML export ZIP to get a single offline index.html.</p>
    <div id=\"dropzone\" class=\"dropzone\">
      <p>Drag & drop ZIP here</p>
      <input id=\"fileInput\" type=\"file\" accept=\".zip\" />
    </div>
    <div class=\"status\" id=\"status\"></div>
  </div>
  <script>
    const dropzone = document.getElementById('dropzone');
    const fileInput = document.getElementById('fileInput');
    const status = document.getElementById('status');

    function setStatus(message) { status.textContent = message; }

    async function uploadFile(file) {
      setStatus('Uploading...');
      const formData = new FormData();
      formData.append('file', file);
      const response = await fetch('/merge', { method: 'POST', body: formData });
      if (!response.ok) {
        setStatus('Error merging: ' + response.statusText);
        return;
      }
      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = 'merged_genspark.zip';
      link.textContent = 'Download merged ZIP';
      status.innerHTML = '';
      status.appendChild(link);
    }

    dropzone.addEventListener('dragover', (event) => {
      event.preventDefault();
      dropzone.classList.add('dragover');
    });
    dropzone.addEventListener('dragleave', () => dropzone.classList.remove('dragover'));
    dropzone.addEventListener('drop', (event) => {
      event.preventDefault();
      dropzone.classList.remove('dragover');
      const file = event.dataTransfer.files[0];
      if (file) uploadFile(file);
    });
    fileInput.addEventListener('change', () => {
      const file = fileInput.files[0];
      if (file) uploadFile(file);
    });
  </script>
</body>
</html>
"""


@app.post("/merge")
async def merge(file: UploadFile = File(...)) -> Response:
    if not file.filename.lower().endswith(".zip"):
        raise HTTPException(status_code=400, detail="Please upload a ZIP file")
    zip_bytes, _ = _read_upload_with_limit(file, MAX_UPLOAD_MB)
    try:
        merged_bytes = merge_zip_bytes(zip_bytes)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return Response(
        merged_bytes,
        media_type="application/zip",
        headers={"Content-Disposition": "attachment; filename=merged_genspark.zip"},
    )
