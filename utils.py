from pypdf import PdfReader


def extract_text(pdf_file) -> str:
    """
    Extract raw text from an uploaded PDF resume.

    Args:
        pdf_file: A file-like object (e.g. from st.file_uploader).

    Returns:
        The extracted text, or an empty string if nothing could be read.
    """
    reader = PdfReader(pdf_file)
    text = ""

    for page in reader.pages:
        page_text = page.extract_text()
        if page_text:
            text += page_text + "\n"

    return text.strip()
