#!/usr/bin/env python
# pdfbm.py — Build PDF bookmarks from a CSV (level,title,page)
# Works with pypdf or PyPDF2.

import sys, argparse, csv, re
from typing import List, Dict, Any, Optional, Tuple

# Prefer pypdf; fall back to PyPDF2
try:
    from pypdf import PdfReader, PdfWriter
except Exception:  # noqa: E722
    from PyPDF2 import PdfReader, PdfWriter  # type: ignore

# ---------- helpers ----------
def parse_int(val: str) -> Optional[int]:
    val = (val or "").strip()
    if not val:
        return None
    m = re.search(r"\d+$", val)
    return int(m.group(0)) if m else None

def add_bm(writer, title: str, page_index: int, parent=None):
    """
    Version-tolerant bookmark insertion:
    - pypdf: add_outline_item(...)
    - PyPDF2: add_bookmark(...)
    Accepts either page index or PageObject depending on lib.
    """
    # pypdf: index
    try:
        return writer.add_outline_item(title, page_index, parent=parent)
    except Exception:
        pass
    # pypdf: PageObject
    try:
        return writer.add_outline_item(title, writer.pages[page_index], parent=parent)
    except Exception:
        pass
    # PyPDF2: index
    try:
        return writer.add_bookmark(title, page_index, parent=parent)
    except Exception:
        pass
    # PyPDF2: PageObject
    try:
        return writer.add_bookmark(title, writer.pages[page_index], parent=parent)
    except Exception as e:
        raise RuntimeError(f"Failed to add bookmark '{title}' at index {page_index}: {e}")

def to_pdf_index(printed_page: int, offset: int, page_base: int, n_pages: int) -> int:
    """
    Convert external page numbers to 0-based PDF indices.
    - printed_page: the number from CSV
    - page_base: 1 if CSV uses printed page numbers; 0 if CSV already uses 0-based indices
    - offset: how many front-matter pages appear before printed page 1 (A–D = 4, etc.)
    """
    idx = offset + (printed_page - page_base)
    if idx < 0: idx = 0
    if idx > n_pages - 1: idx = n_pages - 1
    return idx

def load_level_csv(path: str) -> List[Tuple[int, str, Optional[int]]]:
    """
    Read CSV rows into (level, title, page) tuples.
    CSV must have headers: level,title,page
    """
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        sample = f.read(2048); f.seek(0)
        try:
            dialect = csv.Sniffer().sniff(sample)
        except Exception:
            dialect = csv.excel
        reader = csv.DictReader(f, dialect=dialect)
        if not reader.fieldnames:
            raise ValueError("CSV needs headers: level,title,page")
        # normalize headers
        headers = { (h or "").strip().lower(): h for h in reader.fieldnames }
        must = ["level", "title", "page"]
        if any(h not in headers for h in must):
            raise ValueError("CSV needs headers: level,title,page")
        rows: List[Tuple[int, str, Optional[int]]] = []
        for row in reader:
            title = (row.get(headers["title"]) or "").strip()
            if not title:
                continue
            lvl_raw = (row.get(headers["level"]) or "1").strip()
            try:
                level = max(1, int(lvl_raw))
            except Exception:
                level = 1
            page = parse_int(row.get(headers["page"]) or "")
            rows.append((level, title, page))
        return rows

def build_tree_from_levels(entries: List[Tuple[int, str, Optional[int]]]):
    """
    Turn flat (level,title,page) rows into a nested tree:
    node = {"title": str, "page": Optional[int], "kids": [], "level": int}
    """
    root = {"title": "__ROOT__", "page": None, "kids": [], "level": 0}
    stack = [root]
    for level, title, page in entries:
        node = {"title": title, "page": page, "kids": [], "level": level}
        # pop until parent has lower level
        while stack and level <= stack[-1]["level"]:
            stack.pop()
        stack[-1]["kids"].append(node)
        stack.append(node)
    return root

def infer_parent_pages(node: Dict[str, Any]):
    """
    If a parent has no page, inherit the first child’s page.
    (For when TOCs omit chapter page numbers.)
    """
    for k in node["kids"]:
        infer_parent_pages(k)
    if node["page"] is None and node["kids"]:
        for k in node["kids"]:
            if k["page"] is not None:
                node["page"] = k["page"]
                break

def auto_offset_from_labels(reader) -> Optional[int]:
    """
    Try to detect the PDF index where printed page '1' starts
    using page labels (e.g. Lettered front-matter 'A', 'B', etc.
    follow by Arabic numerals '1', '2', etc.).
    Returns the PDF index of printed page 1, or None.
    """
    # pypdf sometimes exposes page_labels_resolved or page_labels()
    for attr in ("page_labels_resolved", "page_labels"):
        try:
            labels = getattr(reader, attr)
            # dict[int,str]
            if isinstance(labels, dict):
                for i in range(len(reader.pages)):
                    lab = labels.get(i)
                    if isinstance(lab, str) and lab.strip() == "1":
                        return i
                for i, lab in labels.items():
                    if isinstance(lab, str) and lab.strip() == "1":
                        return int(i)
                return None
            # callable
            try:
                resolved = labels()  # type: ignore[operator]
                if isinstance(resolved, dict):
                    for i in range(len(reader.pages)):
                        lab = resolved.get(i)
                        if isinstance(lab, str) and lab.strip() == "1":
                            return i
            except Exception:
                pass
        except Exception:
            pass
    return None

# ---------- CLI ----------
def main():
    ap = argparse.ArgumentParser(
        description="Create PDF bookmarks from a CSV (level,title,page)."
    )
    ap.add_argument("input_pdf")
    ap.add_argument("output_pdf")
    ap.add_argument("csv_path", help="CSV with headers: level,title,page")
    ap.add_argument("--offset", type=int, default=0,
                    help="Front-matter pages before printed page 1 (A–D = 4).")
    ap.add_argument("--page-base", type=int, choices=[0, 1], default=1,
                    help="1 if CSV uses printed page numbers; 0 if CSV uses 0-based PDF indices.")
    ap.add_argument("--auto-offset", action="store_true",
                    help="Try to detect offset from PDF page labels (e.g. letters 'A', 'B', etc. → Arabic '1').")
    ap.add_argument("--no-infer-parent-page", action="store_true",
                    help="Don’t set a parent’s page from its first child when missing.")
    ap.add_argument("--dry-run", action="store_true",
                    help="Parse and print mapping without writing the PDF.")
    args = ap.parse_args()

    entries = load_level_csv(args.csv_path)
    if not entries:
        print("No rows parsed from CSV.")
        sys.exit(2)

    tree = build_tree_from_levels(entries)
    if not args.no_infer_parent_page:
        infer_parent_pages(tree)

    reader = PdfReader(args.input_pdf)
    n_pages = len(reader.pages)

    # Auto-detect offset if asked
    offset = args.offset
    if args.auto_offset:
        auto = auto_offset_from_labels(reader)
        if auto is not None:
            offset = auto
            print(f"[auto-offset] Printed page 1 appears at PDF index {offset}")
        else:
            print("[auto-offset] No page labels found; using --offset", offset)

    writer = PdfWriter()
    for p in reader.pages:
        writer.add_page(p)

    # Ask viewers to open the outline pane, if supported
    try:
        writer.set_page_mode("/UseOutlines")
    except Exception:
        pass

    def rec(nodes, parent=None):
        for node in nodes:
            title = node["title"]
            page = node.get("page")
            if page is None:
                idx = 0
                print(f"[WARN] '{title}' has no page; pointing to page 1 (index 0)")
            else:
                idx = to_pdf_index(page, offset=offset, page_base=args.page_base, n_pages=n_pages)
            print(f"[L{node.get('level','?')}] {title} -> printed:{page} => pdf_idx:{idx}")
            bm = None
            if not args.dry_run:
                bm = add_bm(writer, title, idx, parent=parent)
            # ensure children get incremental levels for logging
            for ch in node["kids"]:
                ch["level"] = node.get("level", 0) + 1
            if node["kids"]:
                rec(node["kids"], parent=bm)

    rec(tree["kids"], parent=None)

    if args.dry_run:
        print("\nDry run complete. No file written.")
        return

    with open(args.output_pdf, "wb") as f:
        writer.write(f)
    print(f"\nSaved: {args.output_pdf}")

if __name__ == "__main__":
    if len(sys.argv) == 1:
        print("Usage:\n  python pdfbm.py input.pdf output.pdf example.csv --offset 4 --page-base 1")
        sys.exit(1)
    main()
