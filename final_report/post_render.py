"""Label the Typst-built PDF as "PDF" in the page's Other Formats list."""
import pathlib

page = pathlib.Path("_manuscript/index.html")
if page.exists():
    s = page.read_text(encoding="utf-8")
    page.write_text(s.replace('<i class="bi bi-file-pdf"></i>Typst</a>', '<i class="bi bi-file-pdf"></i>PDF</a>'), encoding="utf-8")
