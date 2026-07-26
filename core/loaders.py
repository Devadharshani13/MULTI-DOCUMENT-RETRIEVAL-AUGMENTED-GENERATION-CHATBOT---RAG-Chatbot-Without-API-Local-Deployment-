"""
core/loaders.py — Object-Oriented Document Loaders and Factory.
Supports: PDF, DOCX, TXT, CSV, XLSX, PPTX, Images (OCR).
"""

import os
from abc import ABC, abstractmethod
from pathlib import Path
from typing import List, Dict, Any

_ocr_engine = None


def _get_ocr_engine():
    """Return a cached singleton instance of the RapidOCR engine."""
    global _ocr_engine
    if _ocr_engine is None:
        try:
            from rapidocr_onnxruntime import RapidOCR
            _ocr_engine = RapidOCR()
        except ImportError:
            try:
                from rapidocr import RapidOCR
                _ocr_engine = RapidOCR()
            except ImportError:
                pass
    return _ocr_engine


def _sort_ocr_blocks(result) -> str:
    """Group OCR result blocks into horizontal lines, from left to right, sorting top-to-bottom."""
    if not result:
        return ""
        
    blocks = []
    for res in result:
        bbox = res[0]
        text = ""
        for val in res[1:]:
            if isinstance(val, str):
                text = val
                break
            elif isinstance(val, tuple) and len(val) > 0 and isinstance(val[0], str):
                text = val[0]
                break
        
        if not text:
            continue
            
        x_center = sum(pt[0] for pt in bbox) / 4.0
        y_center = sum(pt[1] for pt in bbox) / 4.0
        height = max(pt[1] for pt in bbox) - min(pt[1] for pt in bbox)
        
        blocks.append({
            "x": x_center,
            "y": y_center,
            "text": text.strip(),
            "height": height
        })
        
    if not blocks:
        return ""
        
    # Sort blocks primarily by y-coordinate
    blocks.sort(key=lambda b: b["y"])
    
    # Group blocks into horizontal lines using a robust vertical distance threshold
    lines = []
    for b in blocks:
        placed = False
        for line in lines:
            line_y = sum(item["y"] for item in line) / len(line)
            avg_height = sum(item["height"] for item in line) / len(line)
            threshold = max(avg_height * 0.6, 15)
            if abs(b["y"] - line_y) <= threshold:
                line.append(b)
                placed = True
                break
        if not placed:
            lines.append([b])
            
    # Sort each line from left to right, and sort all lines from top to bottom
    for line in lines:
        line.sort(key=lambda item: item["x"])
    lines.sort(key=lambda line: sum(item["y"] for item in line) / len(line))
    
    # Join text horizontally and vertically
    formatted_lines = []
    for line in lines:
        formatted_lines.append("   ".join(item["text"] for item in line))
        
    return "\n".join(formatted_lines).strip()


class BaseLoader(ABC):
    """Abstract base class for all document loaders."""

    @abstractmethod
    def load(self, filepath: str) -> List[Dict[str, Any]]:
        """Load document from disk and return list of page dictionaries."""
        pass


class PDFLoader(BaseLoader):
    """PDF loader that extracts digital text or falls back to layout-aware OCR."""

    def load(self, filepath: str) -> List[Dict[str, Any]]:
        pages = []
        
        # Try using PyMuPDF (fitz) first
        use_fitz = False
        try:
            import fitz
            use_fitz = True
        except ImportError:
            pass

        ocr_engine = _get_ocr_engine()

        if use_fitz:
            try:
                doc = fitz.open(filepath)
                for i, page in enumerate(doc):
                    text = page.get_text() or ""
                    text = text.strip()
                    
                    # Run OCR if the digital text is empty/meaningless
                    alnum_count = sum(1 for c in text if c.isalnum())
                    if alnum_count < 15 and ocr_engine is not None:
                        zoom = 1.2
                        mat = fitz.Matrix(zoom, zoom)
                        pix = page.get_pixmap(matrix=mat)
                        img_bytes = pix.tobytes("jpeg")
                        
                        result, _ = ocr_engine(img_bytes)
                        if result:
                            text = _sort_ocr_blocks(result)

                    if text:
                        pages.append({
                            "page_content": text,
                            "metadata": {
                                "page_number": i + 1,
                                "document_type": "pdf",
                            }
                        })
                return pages
            except Exception as e:
                print(f"PyMuPDF load failed, falling back to pypdf: {e}")

        # Fallback to pypdf
        from pypdf import PdfReader
        reader = PdfReader(filepath)
        for i, page in enumerate(reader.pages):
            text = page.extract_text() or ""
            text = text.strip()
            
            alnum_count = sum(1 for c in text if c.isalnum())
            if alnum_count < 15 and ocr_engine is not None:
                try:
                    import fitz
                    doc = fitz.open(filepath)
                    fitz_page = doc[i]
                    zoom = 1.2
                    mat = fitz.Matrix(zoom, zoom)
                    pix = fitz_page.get_pixmap(matrix=mat)
                    img_bytes = pix.tobytes("jpeg")
                    result, _ = ocr_engine(img_bytes)
                    if result:
                        text = _sort_ocr_blocks(result)
                except Exception:
                    pass

            if text:
                pages.append({
                    "page_content": text,
                    "metadata": {
                        "page_number": i + 1,
                        "document_type": "pdf",
                    }
                })
        return pages


class DocxLoader(BaseLoader):
    """Microsoft Word (.docx) document loader."""

    def load(self, filepath: str) -> List[Dict[str, Any]]:
        from docx import Document

        doc = Document(filepath)
        full_text = []
        for para in doc.paragraphs:
            if para.text.strip():
                full_text.append(para.text.strip())

        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_text:
                    full_text.append(row_text)

        combined = "\n".join(full_text)
        if not combined:
            return []

        return [{
            "page_content": combined,
            "metadata": {
                "page_number": 1,
                "document_type": "docx",
            }
        }]


class TextLoader(BaseLoader):
    """Plain text (.txt) document loader."""

    def load(self, filepath: str) -> List[Dict[str, Any]]:
        with open(filepath, "r", encoding="utf-8", errors="replace") as f:
            text = f.read().strip()

        if not text:
            return []

        return [{
            "page_content": text,
            "metadata": {
                "page_number": 1,
                "document_type": "txt",
            }
        }]


class CSVLoader(BaseLoader):
    """CSV database loader, converts rows to markdown representation."""

    def load(self, filepath: str) -> List[Dict[str, Any]]:
        import pandas as pd

        try:
            df = pd.read_csv(filepath, dtype=str, encoding="utf-8")
        except UnicodeDecodeError:
            df = pd.read_csv(filepath, dtype=str, encoding="latin-1")

        df.fillna("", inplace=True)

        lines = [" | ".join(df.columns.tolist())]
        lines.append("-" * len(lines[0]))
        for _, row in df.iterrows():
            lines.append(" | ".join(str(v) for v in row.values))

        text = "\n".join(lines)
        return [{
            "page_content": text,
            "metadata": {
                "page_number": 1,
                "document_type": "csv",
            }
        }]


class ExcelLoader(BaseLoader):
    """Microsoft Excel (.xlsx, .xls) spreadsheet loader."""

    def load(self, filepath: str) -> List[Dict[str, Any]]:
        import pandas as pd

        xl = pd.ExcelFile(filepath)
        pages = []
        for i, sheet_name in enumerate(xl.sheet_names):
            df = xl.parse(sheet_name, dtype=str)
            df.fillna("", inplace=True)

            lines = [f"Sheet: {sheet_name}"]
            lines.append(" | ".join(df.columns.tolist()))
            lines.append("-" * 60)
            for _, row in df.iterrows():
                lines.append(" | ".join(str(v) for v in row.values))

            text = "\n".join(lines)
            if text.strip():
                pages.append({
                    "page_content": text,
                    "metadata": {
                        "page_number": i + 1,
                        "document_type": Path(filepath).suffix.lower().strip("."),
                    }
                })
        return pages


class ImageLoader(BaseLoader):
    """Direct image (.png, .jpg, .jpeg) loader utilizing RapidOCR."""

    def load(self, filepath: str) -> List[Dict[str, Any]]:
        engine = _get_ocr_engine()
        if engine is None:
            raise ImportError(
                "OCR libraries are not installed. To analyze image files, please install: "
                "pip install rapidocr-onnxruntime pymupdf"
            )

        try:
            result, _ = engine(filepath)
            if result:
                text = _sort_ocr_blocks(result)
                if text:
                    return [{
                        "page_content": text,
                        "metadata": {
                            "page_number": 1,
                            "document_type": Path(filepath).suffix.lower().strip("."),
                        }
                    }]
        except Exception as e:
            raise RuntimeError(f"OCR image extraction failed: {e}")

        return []


class PowerPointLoader(BaseLoader):
    """Microsoft PowerPoint (.pptx) presentation loader."""

    def load(self, filepath: str) -> List[Dict[str, Any]]:
        try:
            from pptx import Presentation
        except ImportError:
            raise ImportError(
                "PowerPoint support is not installed. To parse PPTX files, please run: "
                "pip install python-pptx"
            )

        try:
            prs = Presentation(filepath)
            pages = []
            for i, slide in enumerate(prs.slides):
                slide_text = []
                for shape in slide.shapes:
                    if hasattr(shape, "text") and shape.text.strip():
                        slide_text.append(shape.text.strip())
                
                text = "\n".join(slide_text).strip()
                if text:
                    pages.append({
                        "page_content": text,
                        "metadata": {
                            "page_number": i + 1,
                            "document_type": "pptx",
                        }
                    })
            return pages
        except Exception as e:
            raise RuntimeError(f"Failed to load PPTX document: {e}")


class LegacyPPTLoader(BaseLoader):
    """Handler for old .ppt files, prompts user to convert."""

    def load(self, filepath: str) -> List[Dict[str, Any]]:
        raise ValueError(
            "Old PowerPoint format (.ppt) is not supported. "
            "Please open this file in PowerPoint and save it as a modern Presentation (.pptx) file before uploading."
        )


class LoaderFactory:
    """Factory class to return concrete BaseLoader instances based on file format."""

    _mapping = {
        ".pdf": PDFLoader,
        ".docx": DocxLoader,
        ".txt": TextLoader,
        ".csv": CSVLoader,
        ".xlsx": ExcelLoader,
        ".xls": ExcelLoader,
        ".png": ImageLoader,
        ".jpg": ImageLoader,
        ".jpeg": ImageLoader,
        ".pptx": PowerPointLoader,
        ".ppt": LegacyPPTLoader,
    }

    @classmethod
    def get_loader(cls, filepath: str) -> BaseLoader:
        ext = Path(filepath).suffix.lower()
        loader_class = cls._mapping.get(ext)
        if loader_class is None:
            raise ValueError(f"Unsupported file format: {ext}")
        return loader_class()
