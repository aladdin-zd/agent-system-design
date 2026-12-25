import zipfile
import re
import xml.etree.ElementTree as ET
from pathlib import Path

EXTERNAL_REL_PATTERN = re.compile(
    r'<Relationship\b[^>]*\bTargetMode="External"[^>]*/>',
    re.IGNORECASE
)
TEMPLATE_TAG_PATTERN = re.compile(
    r'<w:attachedTemplate\b[^>]*/>',
    re.IGNORECASE
)

MAX_UNPACKED = 200 * 1024 * 1024  # total size of all parts, against decompression bombs

class RejectedDocument(ValueError):
    """The document must not reach Word."""

def open_package(path: Path) -> zipfile.ZipFile:
    try:
        package = zipfile.ZipFile(path, "r")
    except zipfile.BadZipFile:  # damaged, or encrypted: an encrypted .docx is not a ZIP file
        raise RejectedDocument("not a readable .docx package (damaged or password-protected)") from None
    # zipfile stops reading a part at its declared size, so the declared sizes can be trusted here
    if sum(item.file_size for item in package.infolist()) > MAX_UNPACKED:
        package.close()
        raise RejectedDocument("the unpacked document is too large")
    return package

def assert_scrubbed(name: str, content: bytes):
    """Fail closed: parse the scrubbed part and reject what the patterns missed."""
    for element in ET.fromstring(content).iter():
        tag = element.tag.rpartition("}")[2]
        if element.get("TargetMode", "Internal") != "Internal" or tag == "attachedTemplate":
            raise RejectedDocument(f"{name}: external reference left after sanitization")

def sanitize_docx(source_path: Path, sanitized_path: Path) -> dict:
    """Strips external relationships and templates; rejects macros and embedded OLE or ActiveX objects."""
    violations = {"external_rels": 0, "attached_templates": 0}

    with open_package(source_path) as zin:
        with zipfile.ZipFile(sanitized_path, "w", zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                name = item.filename.lower()  # OPC part names are case-insensitive
                if name.endswith(".bin"):  # vbaProject.bin, oleObject1.bin, activeX1.bin
                    raise RejectedDocument(f"{item.filename}: active content")
                content = zin.read(item)

                # Sanitize all relationship manifests (*.rels)
                if name.endswith(".rels"):
                    text = content.decode("utf-8", errors="ignore")
                    matches = len(EXTERNAL_REL_PATTERN.findall(text))
                    if matches > 0:
                        violations["external_rels"] += matches
                        content = EXTERNAL_REL_PATTERN.sub("", text).encode("utf-8")

                # Sanitize settings.xml (remove attachedTemplate)
                elif name == "word/settings.xml":
                    text = content.decode("utf-8", errors="ignore")
                    if TEMPLATE_TAG_PATTERN.search(text):
                        violations["attached_templates"] += 1
                        content = TEMPLATE_TAG_PATTERN.sub("", text).encode("utf-8")

                if name.endswith(".rels") or name == "word/settings.xml":
                    assert_scrubbed(item.filename, content)

                zout.writestr(item, content)

    return violations
