import io
import shutil
import zipfile

import pymupdf
import pytest
from sqlalchemy import select

from app.core import config
from app.models import Chunk
from app.services import ingest, office
from app.services.search import keyword_matches
from tests.conftest import (
    pdf_bytes,
    run_worker,
    student_client,
    subject_id,
    teacher_client,
    upload,
)

NOTES = "A stack is a last in first out structure and push adds an item at the top."
W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
A = 'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"'


def make_docx(*paragraphs: str) -> bytes:
    body = "".join(f"<w:p><w:r><w:t>{p}</w:t></w:r></w:p>" for p in paragraphs)
    return zipped({"word/document.xml": f"<w:document {W}><w:body>{body}</w:body></w:document>"})


def make_pptx(*slides: str) -> bytes:
    parts = {"ppt/presentation.xml": "<p/>"}
    for i, text in enumerate(slides, start=1):
        parts[f"ppt/slides/slide{i}.xml"] = f"<p:sld xmlns:p='urn:p' {A}><a:p><a:r><a:t>{text}</a:t></a:r></a:p></p:sld>"
    return zipped(parts)


def zipped(parts: dict[str, str]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, content in parts.items():
            z.writestr(name, content)
    return buf.getvalue()


def test_docx_paragraphs_tabs_and_breaks():
    xml = (f'<w:document {W}><w:body><w:p><w:r><w:t>Stack</w:t></w:r><w:r><w:tab/></w:r>'
           f'<w:r><w:t>basics</w:t></w:r></w:p><w:p/><w:tbl><w:tr><w:tc><w:p><w:r><w:t>In a table</w:t></w:r></w:p>'
           f'</w:tc></w:tr></w:tbl></w:body></w:document>')
    assert office.docx_pages(zipped({"word/document.xml": xml})) == [(None, "Stack basics\n\nIn a table")]


def test_pptx_one_page_per_slide_in_numeric_order():
    deck = make_pptx(*[f"slide number {i}" for i in range(1, 12)])
    pages = office.pptx_pages(deck)
    assert [p for p, _ in pages] == list(range(1, 12))  # slide10 sorts after slide9, not after slide1
    assert pages[9] == (10, "slide number 10")


def test_oversized_part_is_refused(monkeypatch):
    monkeypatch.setattr(office, "MAX_PART_BYTES", 10)
    try:
        office.docx_pages(make_docx("this is longer than ten bytes"))
    except ValueError as e:
        assert "too large" in str(e)
    else:
        raise AssertionError("expected ValueError")


def test_upload_docx_is_chunked_and_searchable_by_a_student(client, db):
    t = teacher_client(db)
    r = upload(t, "stacks.docx", make_docx(NOTES), subject_id=subject_id(db, "KCS-301"))
    assert r.status_code == 201
    run_worker(db)
    assert db.query(Chunk).count() == 1
    hits = student_client(db).get("/search", params={"q": "last in first out"}).json()
    assert hits and hits[0]["title"] == "stacks" and hits[0]["page"] is None


def test_upload_pptx_cites_the_slide(client, db):
    t = teacher_client(db)
    upload(t, "deck.pptx", make_pptx("Intro to the course and its goals", NOTES), subject_id=subject_id(db, "KCS-301"))
    run_worker(db)
    assert sorted(c.page for c in db.query(Chunk)) == [1, 2]
    hit = student_client(db).get("/search", params={"q": "push adds an item"}).json()[0]
    assert hit["page"] == 2


def test_fake_docx_and_old_formats_are_rejected(client, db):
    t = teacher_client(db)
    sid = subject_id(db, "KCS-301")
    assert upload(t, "x.docx", b"just text, not a zip", subject_id=sid).status_code == 415
    assert upload(t, "x.docx", zipped({"hello.txt": "hi"}), subject_id=sid).status_code == 415  # zip, but not Word
    assert upload(t, "x.pptx", make_docx("a word file renamed"), subject_id=sid).status_code == 415
    assert upload(t, "old.doc", b"\xd0\xcf\x11\xe0", subject_id=sid).status_code == 415


def test_office_files_download_with_their_name_and_pdf_stays_inline(client, db):
    t = teacher_client(db)
    sid = subject_id(db, "KCS-301")
    rid = upload(t, "my notes.docx", make_docx(NOTES), subject_id=sid).json()["id"]
    r = t.get(f"/resources/{rid}/file")
    assert r.headers["content-disposition"] == "attachment; filename*=UTF-8''my%20notes.docx"
    assert r.headers["content-type"].startswith("application/vnd.openxmlformats")
    txt = upload(t, "n.txt", NOTES.encode(), subject_id=sid).json()["id"]
    assert t.get(f"/resources/{txt}/file").headers["content-disposition"] == "inline"


def test_corrupt_office_file_fails_the_resource_not_the_worker(client, db, monkeypatch):
    t = teacher_client(db)
    rid = upload(t, "ok.docx", make_docx(NOTES), subject_id=subject_id(db, "KCS-301")).json()["id"]
    monkeypatch.setattr(ingest, "extract_pages", lambda *a: (_ for _ in ()).throw(zipfile.BadZipFile("bad")))
    run_worker(db)
    got = t.get(f"/resources/{rid}").json()
    assert got["status"] == "failed" and got["error"]


# --- scanned PDFs ---

needs_tesseract = pytest.mark.skipif(shutil.which("tesseract") is None, reason="tesseract not installed")


def scanned_pdf(text: str) -> bytes:
    """A PDF whose only content is a picture of the text, like a phone scan."""
    page = pymupdf.open(stream=pdf_bytes(text), filetype="pdf")[0]
    image = page.get_pixmap(dpi=150).tobytes("png")
    doc = pymupdf.open()
    doc.new_page().insert_image(pymupdf.Rect(0, 0, 595, 842), stream=image)
    return doc.tobytes()


@needs_tesseract
def test_scanned_pdf_is_read_with_ocr():
    pages = ingest.extract_pages("scan.pdf", scanned_pdf("A stack is a last in first out structure."))
    assert "last in first out" in pages[0][1].lower() or "stack" in pages[0][1].lower()


@needs_tesseract
def test_scanned_pdf_becomes_searchable(client, db):
    t = teacher_client(db)
    upload(t, "scan.pdf", scanned_pdf("A stack is a last in first out structure and push adds an item."),
           subject_id=subject_id(db, "KCS-301"))
    run_worker(db)
    assert db.query(Chunk).count() >= 1
    assert student_client(db).get("/search", params={"q": "stack structure"}).json()


def test_text_pdf_is_not_ocred(monkeypatch):
    monkeypatch.setattr(ingest, "_ocr", lambda page: (_ for _ in ()).throw(AssertionError("must not OCR")))
    assert ingest.extract_pages("t.pdf", pdf_bytes(NOTES))[0][1].strip().startswith("A stack")


def test_ocr_is_capped_per_file_and_failures_do_not_break_the_file(monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda name: "/usr/bin/tesseract")
    monkeypatch.setattr(config, "OCR_MAX_PAGES", 2)
    calls = []
    monkeypatch.setattr(ingest, "_ocr", lambda page: calls.append(page.number) or "")
    doc = pymupdf.open()
    for _ in range(4):
        doc.new_page().insert_image(pymupdf.Rect(0, 0, 100, 100), stream=_png())
    ingest.extract_pages("s.pdf", doc.tobytes())
    assert calls == [0, 1]  # pages 3 and 4 are skipped, not OCRed


def _png() -> bytes:
    return pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 8, 8), False).tobytes("png")


@needs_tesseract
def test_a_blank_scan_fails_with_a_clear_message(client, db):
    doc = pymupdf.open()
    doc.new_page().insert_image(pymupdf.Rect(0, 0, 100, 100), stream=_png())
    t = teacher_client(db)
    rid = upload(t, "blank.pdf", doc.tobytes(), subject_id=subject_id(db, "KCS-301")).json()["id"]
    run_worker(db)
    got = t.get(f"/resources/{rid}").json()
    assert got["status"] == "failed" and "OCR" in got["error"]


# --- keyword search ---


def test_keyword_search_falls_back_to_any_word_but_flags_only_full_matches(client, db):
    t = teacher_client(db)
    sid = subject_id(db, "KCS-301")
    upload(t, "s.txt", b"A stack is a last in first out structure. Push adds an item at the top.", subject_id=sid)
    upload(t, "q.txt", b"A queue is first in first out. Enqueue adds an item at the rear of the queue.", subject_id=sid)
    upload(t, "g.txt", b"Graphs have vertices and edges. Dijkstra finds shortest paths in weighted graphs.", subject_id=sid)
    run_worker(db)
    base = select(Chunk.id)
    text = {c.id: c.text for c in db.query(Chunk)}

    ids, exact = keyword_matches(db, base, "stack push")  # both words in one chunk
    assert [text[i][:7] for i in ids] == ["A stack"] and exact == set(ids)

    ids, exact = keyword_matches(db, base, "what is a stack and how does enqueue work with a heap")
    assert exact == set()  # no chunk has every word...
    assert {text[i][:7] for i in ids} == {"A stack", "A queue"}  # ...but both partial matches are found
    assert keyword_matches(db, base, "the of and") == ([], set())  # only stop words: no error, no match
