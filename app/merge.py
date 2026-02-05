import json
import os
import re
import shutil
import tempfile
import zipfile
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path
from typing import Iterable, List, Optional, Tuple


HTML_EXTENSIONS = {".html", ".htm"}


class TitleParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self._capture_title = False
        self._capture_h1 = False
        self._capture_h2 = False
        self.title: Optional[str] = None
        self.h1: Optional[str] = None
        self.h2: Optional[str] = None

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]) -> None:
        if tag.lower() == "title":
            self._capture_title = True
        elif tag.lower() == "h1":
            self._capture_h1 = True
        elif tag.lower() == "h2":
            self._capture_h2 = True

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "title":
            self._capture_title = False
        elif tag.lower() == "h1":
            self._capture_h1 = False
        elif tag.lower() == "h2":
            self._capture_h2 = False

    def handle_data(self, data: str) -> None:
        text = data.strip()
        if not text:
            return
        if self._capture_title and self.title is None:
            self.title = text
        elif self._capture_h1 and self.h1 is None:
            self.h1 = text
        elif self._capture_h2 and self.h2 is None:
            self.h2 = text


def extract_title(html_text: str, fallback: str) -> str:
    parser = TitleParser()
    try:
        parser.feed(html_text)
    except Exception:
        return fallback
    return parser.title or parser.h1 or parser.h2 or fallback


def safe_extract_zip(zip_path: Path, dest_dir: Path) -> None:
    with zipfile.ZipFile(zip_path) as zf:
        for info in zf.infolist():
            if info.filename.endswith("/"):
                continue
            target_path = dest_dir / info.filename
            resolved = target_path.resolve()
            if not str(resolved).startswith(str(dest_dir.resolve())):
                raise ValueError(f"Unsafe path in zip: {info.filename}")
            target_path.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info) as src, open(target_path, "wb") as dst:
                shutil.copyfileobj(src, dst)


def is_html_file(path: Path) -> bool:
    return path.suffix.lower() in HTML_EXTENSIONS


def find_slide_html_files(root: Path) -> List[Path]:
    html_files = [path for path in root.rglob("*") if path.is_file() and is_html_file(path)]
    if not html_files:
        return []
    index_candidates = [path for path in html_files if path.name.lower() == "index.html"]
    if len(html_files) > 1 and index_candidates:
        html_files = [path for path in html_files if path.name.lower() != "index.html"]
    return html_files


def _numeric_key(name: str) -> Optional[int]:
    match = re.search(r"(\d+)", name)
    if not match:
        return None
    return int(match.group(1))


def sort_slide_paths(paths: Iterable[Path]) -> List[Path]:
    def sort_key(path: Path) -> Tuple[int, int, str]:
        num = _numeric_key(path.name)
        if num is None:
            return (1, 0, path.name.lower())
        return (0, num, path.name.lower())

    return sorted(paths, key=sort_key)


def insert_base_href(html_text: str, base_href: str) -> str:
    if re.search(r"<base\s", html_text, flags=re.IGNORECASE):
        return html_text
    base_tag = f"<base href=\"{base_href}\">"
    head_match = re.search(r"<head[^>]*>", html_text, flags=re.IGNORECASE)
    if head_match:
        insert_at = head_match.end()
        return html_text[:insert_at] + base_tag + html_text[insert_at:]
    html_match = re.search(r"<html[^>]*>", html_text, flags=re.IGNORECASE)
    if html_match:
        insert_at = html_match.end()
        return html_text[:insert_at] + f"<head>{base_tag}</head>" + html_text[insert_at:]
    return f"<head>{base_tag}</head>" + html_text


@dataclass
class SlideData:
    title: str
    content: str
    filename: str


def build_slide_data(slide_path: Path, root: Path) -> SlideData:
    text = slide_path.read_text(encoding="utf-8", errors="ignore")
    rel_dir = slide_path.parent.relative_to(root)
    base_href = "./" if rel_dir.as_posix() == "." else f"{rel_dir.as_posix().rstrip('/')}/"
    text = insert_base_href(text, base_href)
    title = extract_title(text, slide_path.name)
    return SlideData(title=title, content=text, filename=slide_path.name)


def build_index_html(slides: List[SlideData]) -> str:
    slide_payload = [
        {"title": slide.title, "content": slide.content, "filename": slide.filename}
        for slide in slides
    ]
    slides_json = json.dumps(slide_payload).replace("</", "<\\/")
    return f"""<!doctype html>
<html lang=\"en\">
<head>
  <meta charset=\"utf-8\">
  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">
  <title>Merged Genspark Presentation</title>
  <style>
    :root {{
      color-scheme: light dark;
      --bg: #0f172a;
      --panel: #111827;
      --text: #f8fafc;
      --muted: #cbd5f5;
      --accent: #38bdf8;
      --border: rgba(148,163,184,0.2);
    }}
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; font-family: "Segoe UI", system-ui, sans-serif; background: var(--bg); color: var(--text); }}
    header {{ display: flex; align-items: center; gap: 12px; padding: 12px 16px; border-bottom: 1px solid var(--border); background: var(--panel); }}
    header h1 {{ font-size: 16px; margin: 0; font-weight: 600; }}
    .layout {{ display: flex; min-height: calc(100vh - 58px); }}
    nav {{ width: 240px; background: #0b1220; border-right: 1px solid var(--border); overflow-y: auto; transition: width 0.2s ease; }}
    nav.collapsed {{ width: 0; overflow: hidden; }}
    nav ul {{ list-style: none; margin: 0; padding: 8px; }}
    nav li {{ margin-bottom: 6px; }}
    nav button {{ width: 100%; text-align: left; background: transparent; border: 1px solid transparent; color: var(--muted); padding: 8px 10px; border-radius: 8px; cursor: pointer; }}
    nav button.active {{ border-color: var(--accent); color: var(--text); background: rgba(56,189,248,0.1); }}
    nav button:focus {{ outline: 2px solid var(--accent); outline-offset: 1px; }}
    main {{ flex: 1; padding: 16px; display: flex; flex-direction: column; gap: 12px; }}
    .controls {{ display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }}
    .controls button, .controls label {{ background: #1f2937; color: var(--text); border: 1px solid var(--border); padding: 8px 12px; border-radius: 8px; cursor: pointer; font-size: 14px; }}
    .controls button:focus, .controls input:focus + span {{ outline: 2px solid var(--accent); outline-offset: 1px; }}
    .controls .counter {{ margin-left: auto; color: var(--muted); font-size: 14px; }}
    .slide-frame {{ flex: 1; width: 100%; border: 1px solid var(--border); border-radius: 12px; overflow: hidden; background: #111; }}
    .slide-frame iframe {{ width: 100%; height: 100%; border: none; background: #fff; }}
    .scroll-mode .slide-frame {{ height: auto; }}
    .scroll-mode .slide-frame iframe {{ height: 80vh; margin-bottom: 16px; }}
    .hidden {{ display: none; }}
  </style>
</head>
<body>
  <header>
    <button id=\"toggleSidebar\" aria-label=\"Toggle slide list\">☰</button>
    <h1>Merged Genspark Presentation</h1>
  </header>
  <div class=\"layout\">
    <nav id=\"sidebar\">
      <ul id=\"slideList\"></ul>
    </nav>
    <main>
      <div class=\"controls\">
        <button id=\"prevBtn\">Prev</button>
        <button id=\"nextBtn\">Next</button>
        <label><input id=\"scrollToggle\" type=\"checkbox\"> <span>Scroll mode</span></label>
        <span class=\"counter\" id=\"counter\"></span>
      </div>
      <div id=\"singleView\" class=\"slide-frame\">
        <iframe id=\"slideFrame\" title=\"Slide viewer\"></iframe>
      </div>
      <div id=\"scrollView\" class=\"hidden\"></div>
    </main>
  </div>
  <script>
    const slides = {slides_json};
    const slideList = document.getElementById('slideList');
    const slideFrame = document.getElementById('slideFrame');
    const counter = document.getElementById('counter');
    const prevBtn = document.getElementById('prevBtn');
    const nextBtn = document.getElementById('nextBtn');
    const scrollToggle = document.getElementById('scrollToggle');
    const scrollView = document.getElementById('scrollView');
    const singleView = document.getElementById('singleView');
    const sidebar = document.getElementById('sidebar');
    let current = 0;

    function renderList() {{
      slideList.innerHTML = '';
      slides.forEach((slide, index) => {{
        const li = document.createElement('li');
        const btn = document.createElement('button');
        btn.textContent = `${{index + 1}}. ${{slide.title}}`;
        btn.addEventListener('click', () => selectSlide(index));
        if (index === current) btn.classList.add('active');
        li.appendChild(btn);
        slideList.appendChild(li);
      }});
    }}

    function updateCounter() {{
      counter.textContent = `${{current + 1}} / ${{slides.length}}`;
    }}

    function selectSlide(index) {{
      if (index < 0 || index >= slides.length) return;
      current = index;
      slideFrame.srcdoc = slides[current].content;
      updateCounter();
      renderList();
    }}

    function renderScrollView() {{
      scrollView.innerHTML = '';
      slides.forEach((slide, index) => {{
        const wrapper = document.createElement('div');
        wrapper.className = 'slide-frame';
        const iframe = document.createElement('iframe');
        iframe.title = `Slide ${{index + 1}}`;
        iframe.srcdoc = slide.content;
        wrapper.appendChild(iframe);
        scrollView.appendChild(wrapper);
      }});
    }}

    prevBtn.addEventListener('click', () => selectSlide(current - 1));
    nextBtn.addEventListener('click', () => selectSlide(current + 1));

    document.addEventListener('keydown', (event) => {{
      if (['ArrowLeft', 'PageUp'].includes(event.key)) {{
        selectSlide(current - 1);
      }} else if (['ArrowRight', 'PageDown'].includes(event.key)) {{
        selectSlide(current + 1);
      }}
    }});

    scrollToggle.addEventListener('change', () => {{
      const enabled = scrollToggle.checked;
      if (enabled) {{
        renderScrollView();
        scrollView.classList.remove('hidden');
        singleView.classList.add('hidden');
      }} else {{
        scrollView.classList.add('hidden');
        singleView.classList.remove('hidden');
      }}
    }});

    document.getElementById('toggleSidebar').addEventListener('click', () => {{
      sidebar.classList.toggle('collapsed');
    }});

    renderList();
    selectSlide(0);
  </script>
</body>
</html>
"""


def copy_assets(src_root: Path, dest_root: Path, exclude: Iterable[Path]) -> None:
    exclude_set = {path.resolve() for path in exclude}
    for path in src_root.rglob("*"):
        if path.is_dir():
            continue
        if path.resolve() in exclude_set:
            continue
        if is_html_file(path):
            continue
        rel = path.relative_to(src_root)
        target = dest_root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)


def merge_zip_to_dir(zip_path: Path, output_dir: Path) -> Path:
    with tempfile.TemporaryDirectory() as tempdir:
        tempdir_path = Path(tempdir)
        extract_dir = tempdir_path / "extract"
        extract_dir.mkdir(parents=True, exist_ok=True)
        safe_extract_zip(zip_path, extract_dir)
        slides = find_slide_html_files(extract_dir)
        ordered = sort_slide_paths(slides)
        if not ordered:
            raise ValueError("No slide HTML files found in the ZIP")
        slide_data = [build_slide_data(path, extract_dir) for path in ordered]
        index_html = build_index_html(slide_data)

        output_dir.mkdir(parents=True, exist_ok=True)
        copy_assets(extract_dir, output_dir, exclude=ordered)
        (output_dir / "index.html").write_text(index_html, encoding="utf-8")
        return output_dir


def merge_zip_to_zip(zip_path: Path, output_zip: Path) -> None:
    with tempfile.TemporaryDirectory() as tempdir:
        output_dir = Path(tempdir) / "merged"
        merge_zip_to_dir(zip_path, output_dir)
        with zipfile.ZipFile(output_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for path in output_dir.rglob("*"):
                if path.is_file():
                    zf.write(path, path.relative_to(output_dir))


def merge_zip_bytes(zip_bytes: bytes) -> bytes:
    with tempfile.TemporaryDirectory() as tempdir:
        tempdir_path = Path(tempdir)
        input_zip = tempdir_path / "input.zip"
        input_zip.write_bytes(zip_bytes)
        output_zip = tempdir_path / "output.zip"
        merge_zip_to_zip(input_zip, output_zip)
        return output_zip.read_bytes()
