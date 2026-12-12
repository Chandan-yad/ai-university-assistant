"""Text from .docx and .pptx. Both are ZIP files of XML, so the standard library is enough."""

import io
import re
import zipfile
from xml.etree import ElementTree as ET

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
MAX_PART_BYTES = 50 * 2**20  # an uploaded zip is untrusted: refuse parts that inflate beyond this
MAX_SLIDES = 500
MAIN_PART = {".docx": "word/document.xml", ".pptx": "ppt/presentation.xml"}


def is_valid(ext: str, data: bytes) -> bool:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            return MAIN_PART[ext] in z.namelist()
    except zipfile.BadZipFile:
        return False


def _root(z: zipfile.ZipFile, name: str) -> ET.Element:
    if z.getinfo(name).file_size > MAX_PART_BYTES:
        raise ValueError(f"{name} is too large to read")
    return ET.fromstring(z.read(name))


def _paragraphs(root: ET.Element, para: str, text: str, extra: dict[str, str]) -> str:
    """Paragraphs separated by a blank line, which is what the chunker splits on."""
    out = []
    for p in root.iter(para):
        parts = []
        for e in p.iter():
            if e.tag == text:
                parts.append(e.text or "")
            elif e.tag in extra:
                parts.append(extra[e.tag])
        line = "".join(parts).strip()
        if line:
            out.append(line)
    return "\n\n".join(out)


def docx_pages(data: bytes) -> list[tuple[int | None, str]]:
    # shortcut: no page numbers (Word lays pages out at display time); headers, footnotes and text boxes are skipped
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        root = _root(z, "word/document.xml")
    return [(None, _paragraphs(root, f"{W}p", f"{W}t", {f"{W}tab": " ", f"{W}br": " "}))]


def pptx_pages(data: bytes) -> list[tuple[int | None, str]]:
    """One page per slide, so a citation reads "slide 4"."""
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        # shortcut: file-name order, which is slide order unless the deck was reordered in an odd tool
        slides = sorted(
            (int(m.group(1)), n) for n in z.namelist() if (m := re.fullmatch(r"ppt/slides/slide(\d+)\.xml", n))
        )[:MAX_SLIDES]
        return [
            (number, _paragraphs(_root(z, name), f"{A}p", f"{A}t", {f"{A}br": " "}))
            for number, name in slides
        ]
