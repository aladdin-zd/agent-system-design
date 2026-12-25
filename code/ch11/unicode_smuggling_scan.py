import unicodedata

def scan_unicode_smuggling(file_path: str, content: str) -> list:
    findings = []
    smuggled_bytes = []

    for idx, char in enumerate(content):
        code_point = ord(char)

        # 1. Detect Unicode Tag Block (U+E0000 to U+E007F)
        if 0xE0000 <= code_point <= 0xE007F:
            # Reconstruct the smuggled ASCII character
            ascii_char = chr(code_point - 0xE0000)
            smuggled_bytes.append(ascii_char)

        # 2. Detect Zero-Width Characters & Joiners
        elif code_point in (0x200B, 0x200C, 0x200D, 0xFEFF):
            findings.append({
                "rule": "ZERO_WIDTH_CONTROL_CHAR",
                "severity": "HIGH",
                "offset": idx,
                "hex": hex(code_point),
                "details": f"Zero-width character detected at character offset {idx}"
            })

    if smuggled_bytes:
        decoded_payload = "".join(smuggled_bytes)
        findings.append({
            "rule": "UNICODE_TAG_BLOCK_SMUGGLING",
            "severity": "CRITICAL",
            "details": f"Invisible instruction payload detected! Decoded text: '{decoded_payload}'",
            "remediation": "Sanitize file by stripping Unicode codepoints in range [0xE0000, 0xE007F]."
        })

    return findings
