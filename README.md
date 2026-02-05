# Genspark Slide Merger

Merge a Genspark HTML export (one HTML file per slide plus assets) into a single offline presentation with slide navigation and a scroll mode. The app isolates each slide in an `iframe` with `srcdoc` to avoid CSS/JS conflicts.

## Features
- Upload a ZIP export and receive a merged ZIP with a single `index.html`.
- Next/Prev controls, keyboard navigation, slide counter, and collapsible sidebar.
- Scroll mode to view all slides vertically for quick review/printing.
- CLI for batch usage.
- Zip Slip protection and upload size limits.

## Expected Input Structure
```
export.zip
├── 1.html
├── 2.html
├── slide_03.html
├── assets/
│   ├── styles.css
│   └── images/
│       └── hero.png
└── static/
    └── app.js
```
Nested folders are supported. Relative asset links inside slide HTML remain valid via a `<base href="...">` insertion.

## Output
The merged ZIP will contain:
```
merged_genspark.zip
├── index.html
├── assets/
│   └── ...
└── static/
    └── ...
```

## Running Locally (Windows-friendly)
1. **Install Python 3.10+**
2. **Create a virtual environment:**
   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   ```
3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
4. **Start the server:**
   ```bash
   uvicorn app.main:app --reload
   ```
5. Open <http://127.0.0.1:8000> and upload your ZIP.

### Configure Upload Limit
Set `MAX_UPLOAD_MB` before running the server:
```bash
set MAX_UPLOAD_MB=100
```

## CLI Usage
```bash
python merge_cli.py input.zip output.zip
```

## Tests
```bash
pytest
```

## Notes & Assumptions
- Slide HTML files are detected by `.html`/`.htm` extension.
- If multiple HTML files exist, `index.html` is ignored in favor of numbered slide files.
- Slides are sorted by the first numeric portion of the filename; if no number is found, alphabetical order is used.
- Titles are derived from `<title>`, then `<h1>`, then `<h2>`, then filename.
- Assets are copied as-is; HTML slide files are not copied into the merged output.
