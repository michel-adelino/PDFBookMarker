# PDFBookMarker (`pdfbm.py`)

PDFBookMarker (`pdfbm.py`) is a command-line tool for adding or replacing bookmarks in PDF files using a simple CSV input.  

It’s useful for:
- Adding bookmarks to PDFs that don’t have them.
- Correcting broken or misaligned bookmarks in existing PDFs.

The script works with both [pypdf](https://pypdf.readthedocs.io/) and [PyPDF2](https://pypi.org/project/PyPDF2/).

There's a simple executible version available that uses a GUI and makes things quite easy.

<img width="526" height="324" alt="Screenshot 2025-08-23 052744" src="https://github.com/user-attachments/assets/922f3fed-b090-4e2d-a097-84ece578b2d0" />

PDFBookMakrer GUI

<img width="526" height="324" alt="Screenshot 2025-08-23 053258" src="https://github.com/user-attachments/assets/f2a6d068-4c00-415e-8468-4d6d44eb0dc9" />

A look at the GUI in use.


---

## Features
- **CSV-driven bookmarks** — define bookmarks in a spreadsheet-friendly format (`level,title,page`).
- **Hierarchical structure** — supports nested bookmarks (e.g. chapters → sections → subsections).
- **Offset handling** — map “printed” page numbers to PDF indices, useful when a document has Roman numeral front matter (i–xv) or unnumbered inserts.
- **Automatic offset detection** — optionally detect where printed page `1` starts using PDF page labels.
- **Parent page inference** — auto-assigns a parent’s page number from its first child if missing.
- **Dry run mode** — preview bookmark mappings without writing a file.
- **Compatibility** — works with both `pypdf` and `PyPDF2`.

---

## Download PDFBookMarker GUI
You can download the GUI version of PDFBookMarker as an executable and get started right away.

[Download the latest Windows EXE](https://github.com/Stripedog/PDFBookMarker/releases/tag/v0.1.0)

### "My Antivirus Flagged pdfbm_gui.exe as Dangerous"
Yeah, Windows Defender will likely mark it as "Trojan:Win32/Wacatac.B!", Avast and AVG may mark it as "Win64::UnwantedX-gen [PUP]", and some others may mark it as a Trojan, Backdoor, or otherwise malicious or unsafe.

This is a false flag and a known issue with using PyInstaller, though it's not really PyInstaller's fault. Malware authors and other malicious developers use PyInstaller (and methods similar to what PyInstaller does) to create their malicious software. This means that most PyInstaller-built programs tend to get false flagged by some antivirus software.

I assure you that the executable is safe to use; you can whitelist it in your antivrus. But you don't have to take my word for it; feel free to compile the executable yourself, all the code I used with PyInstaller to create it is here for you to see. Or use the CLI method; that .py script doesn't get flagged at all.

## Installation
If you don't want to bother with CLI (Command Line Interface) or deal with python directly, just download PDFBookMarker GUI as mentioned above.

If, however, you know what you're doing or at least think you know what you're doing (like me), then clone the repository and install dependencies:

```bash
git clone https://github.com/Stripedog/PDFBookMarker.git
cd pdfbm
pip install pypdf PyPDF2
```

Python 3.13+ is recommended.

---

## CSV Format

The script expects a CSV with headers:

```csv
level,title,page
1,Chapter 1,1
2,Section 1.1,3
2,Section 1.2,7
1,Chapter 2,12
```

- **level** → Depth of the bookmark (1 = top-level, 2 = child, etc.)
- **title** → The text shown in the PDF bookmark panel. Due to the nature of CSV, you'll need to omit any commas in a title.
- **page** → The printed page number (or PDF index, depending on `--page-base`).

See [example.csv](example.csv) for a working sample.

---

## Usage

Basic command:

```bash
py pdfbm.py input.pdf output.pdf bookmarks.csv
```

### Options

- `--offset N`  
  Number of front-matter pages before printed page 1 (e.g. `--offset 4` if the first four pages are i–iv).  
  Default: `0`.

- `--page-base {0,1}`  
  Whether the CSV uses PDF indices (`0`) or printed page numbers (`1`).  
  Default: `1`.

- `--auto-offset`  
  Try to detect the correct offset automatically from PDF page labels.

- `--no-infer-parent-page`  
  Disable inferring parent page numbers from the first child.

- `--dry-run`  
  Don’t write output; just print the resolved bookmark mapping.

### Example

```bash
py pdfbm.py mydoc.pdf mydoc_bookmarked.pdf example.csv --offset 4 --page-base 1
```

This will:
- Read bookmarks from `example.csv`
- Shift all page references by 4 (to account for front matter)
- Treat the CSV `page` column as printed numbers starting from 1
- Save the result to `mydoc_bookmarked.pdf`

---

## Example Output

During processing, the script logs how bookmarks are mapped:

```
[L1] Chapter 1 -> printed:1 => pdf_idx:4
[L2] Section 1.1 -> printed:3 => pdf_idx:6
[L2] Section 1.2 -> printed:7 => pdf_idx:10
[L1] Chapter 2 -> printed:12 => pdf_idx:15

Saved: mydoc_bookmarked.pdf
```

---

## Why This Exists
PDF bookmarks are critical for navigation, but many scanned or exported PDFs lack them, or have broken links due to page offsets. This script makes it quick and repeatable to rebuild a proper bookmark tree using nothing more than a spreadsheet.

---

## License
MIT License. See [LICENSE](LICENSE) for details.
