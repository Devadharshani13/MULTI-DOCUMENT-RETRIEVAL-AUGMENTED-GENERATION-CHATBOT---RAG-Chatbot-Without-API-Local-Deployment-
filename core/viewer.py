"""
core/viewer.py — PDF/Text document viewer with in-app rendering (OOP version).
Uses streamlit-pdf-viewer if installed, with a clean download fallback.
"""

import os
import hashlib
import streamlit as st
from typing import Optional


class DocumentViewer:
    """Encapsulates rendering logic for PDF, image, text, and tabular previews in Streamlit."""

    @staticmethod
    def _make_key(filepath: str, page_number: int, suffix: str = "") -> str:
        """Generate a short unique key for Streamlit components from file path and page number."""
        raw = f"{filepath}:{page_number}:{suffix}"
        return "pv_" + hashlib.md5(raw.encode()).hexdigest()[:12]

    @classmethod
    def show_pdf_viewer(cls, filepath: str, page_number: int = 1, caller: str = "") -> None:
        """Renders a PDF page, falling back to a download button if streamlit-pdf-viewer is missing."""
        if not os.path.exists(filepath):
            st.error(f"📄 File not found: {filepath}")
            return

        ext = os.path.splitext(filepath)[1].lower()
        if ext != ".pdf":
            cls._show_text_preview(filepath, caller=caller)
            return

        try:
            from streamlit_pdf_viewer import pdf_viewer
            with open(filepath, "rb") as f:
                pdf_bytes = f.read()

            st.markdown(f"**📄 {os.path.basename(filepath)}** — Page {page_number}")
            pdf_viewer(
                input=pdf_bytes,
                pages_to_render=[page_number],
                width=700,
                key=cls._make_key(filepath, page_number, caller),
            )
        except ImportError:
            cls._show_pdf_fallback(filepath, page_number, caller=caller)
        except Exception as e:
            st.error(f"PDF viewer error: {e}")
            cls._show_pdf_fallback(filepath, page_number, caller=caller)

    @classmethod
    def _show_pdf_fallback(cls, filepath: str, page_number: int, caller: str = "") -> None:
        """Standard fallback offering direct downloads if in-app rendering fails or is unavailable."""
        st.info(
            f"📄 **{os.path.basename(filepath)}** — Page {page_number}\n\n"
            "Install `streamlit-pdf-viewer` for in-app PDF preview."
        )
        with open(filepath, "rb") as f:
            pdf_bytes = f.read()
        st.download_button(
            label=f"⬇️ Download {os.path.basename(filepath)}",
            data=pdf_bytes,
            file_name=os.path.basename(filepath),
            mime="application/pdf",
            key=cls._make_key(filepath, page_number, f"dl_{caller}"),
        )

    @classmethod
    def _show_text_preview(cls, filepath: str, caller: str = "") -> None:
        """Shows previews for textual, tabular, or image files."""
        ext = os.path.splitext(filepath)[1].lower()
        st.markdown(f"**📄 {os.path.basename(filepath)}** preview")

        try:
            if ext in [".txt", ".csv"]:
                with open(filepath, "r", encoding="utf-8", errors="replace") as f:
                    content = f.read(3000)
                st.code(content, language="text")
            elif ext in [".xlsx", ".xls"]:
                import pandas as pd
                df = pd.read_excel(filepath)
                st.dataframe(df.head(50))
            elif ext == ".docx":
                from docx import Document
                doc = Document(filepath)
                text = "\n".join(p.text for p in doc.paragraphs if p.text.strip())
                st.text_area(
                    "Content preview",
                    text[:3000],
                    height=400,
                    key=cls._make_key(filepath, 1, f"ta_{caller}"),
                )
            elif ext in [".png", ".jpg", ".jpeg"]:
                st.image(filepath, use_container_width=True)
            else:
                st.warning("Preview not available for this file type.")
        except Exception as e:
            st.error(f"Could not preview file: {e}")

    @classmethod
    def show_document_viewer_modal(
        cls,
        filename: str,
        filepath: str,
        page_number: int = 1,
        doc_type: str = "pdf",
        caller: str = "",
    ) -> None:
        """Displays document viewer embedded inside a Streamlit expander container."""
        with st.expander(f"📖 Viewing: {filename} (Page {page_number})", expanded=True):
            if doc_type == "pdf":
                cls.show_pdf_viewer(filepath, page_number, caller=caller or filename)
            else:
                cls._show_text_preview(filepath, caller=caller or filename)
