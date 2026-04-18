import re
from typing import List


class TenderTextPreprocessor:
    def __init__(self):
        # ... (keep your existing patterns here)
        self.noise_patterns = [
            r"\(cid:\d+\)",
            r"\+",
            r"(?im)^downloaded on:?.*$",
        ]
        self.header_footer_patterns = [
            r"(?im)^government e-?marketplace.*$",
            r"(?im)^https?://gem\.gov\.in.*$",
        ]

    def preprocess(self, text: str) -> str:
        if not text:
            return ""
        text = self._remove_known_noise(text)
        text = self._remove_known_headers_footers(text)
        text = self._remove_non_english(text)
        text = self._fix_spacing(text)
        text = self._clean_whitespace(text)
        return text.strip()

    def _remove_known_noise(self, text: str) -> str:
        out = text
        for pattern in self.noise_patterns:
            try:
                out = re.sub(pattern, " ", out)
            except re.error:
                # Ignore malformed pattern entries to avoid breaking preprocessing.
                continue
        return out

    def _remove_known_headers_footers(self, text: str) -> str:
        out = text
        for pattern in self.header_footer_patterns:
            try:
                out = re.sub(pattern, " ", out)
            except re.error:
                continue
        return out

    def _remove_non_english(self, text: str) -> str:
        """Removes Indian scripts while preserving technical symbols"""
        text = re.sub(r"[\u0900-\u0D7F]+", " ", text)  # Remove Hindi/Bengali/etc
        # Preserve: ASCII + Degree(°), Plus-Minus(±), Micro(µ), Squared(²)
        text = re.sub(r"[^\x00-\x7F°±µ²\s]+", " ", text)
        return text

    def _fix_spacing(self, text: str) -> str:
        """Standardizes spaces without merging independent numbers"""
        text = re.sub(r"([.!?;:,])([A-Z])", r"\1 \2", text)
        # Only merge numbers if they look like currency (e.g., 10 00 000)
        text = re.sub(r"(?<=\d)\s(?=\d{2,3})", "", text)
        return re.sub(r" {2,}", " ", text)

    def _clean_whitespace(self, text: str) -> str:
        return re.sub(r"\n{3,}", "\n\n", text)



def preprocess_tender_text(text: str) -> str:
    return TenderTextPreprocessor().preprocess(text)


# --- Docling-specific cleaning pipeline ---
import html
from typing import Tuple


def unescape_html_entities(text: str) -> str:
    """Convert HTML entities (&lt;, &gt;, &amp;, etc.) to characters."""
    if not text:
        return text
    return html.unescape(text)


def remove_glyph_artifacts(text: str) -> str:
    """Remove GLYPH and font artifacts introduced by Docling conversion.

    Examples cleaned:
      - GLYPH<c=1,font=/QODAAA+Mangal-Regular>
      - GLYPH&lt;c=1,font=/QODAAA+Mangal-Regular&gt;
      - stray sequences like /QODAAA+Mangal-Regular or <c=...>
    """
    if not text:
        return text

    # Remove 'GLYPH<...>' style tags
    text = re.sub(r"GLYPH<[^>]*>", " ", text)
    # Remove escaped GLYPH &lt;...&gt; forms
    text = re.sub(r"GLYPH&lt;[^&]*&gt;", " ", text)

    # Remove inline <c=...> style fragments left-over from Docling
    text = re.sub(r"<c=[^>]*>", " ", text)
    text = re.sub(r"&lt;c=[^&]*&gt;", " ", text)

    # Remove references to embedded font names like /QODAAA+Mangal-Regular
    text = re.sub(r"/QOD[A-Za-z0-9+\-_.]+", " ", text)

    # Remove stray sequences like GLYPH;c= or odd tag markers
    text = re.sub(r"GLYPH[;:\s]*", " ", text)

    return text


def normalize_whitespace(text: str) -> str:
    """Collapse excessive whitespace while preserving paragraph breaks and table pipes."""
    if not text:
        return text
    # Preserve two newlines for paragraph separation, collapse more than two into two
    text = re.sub(r"\n{3,}", "\n\n", text)
    # Replace multiple spaces with single space (but keep line starts intact)
    text = re.sub(r"[ \t]{2,}", " ", text)
    # Trim trailing spaces on lines
    text = "\n".join([ln.rstrip() for ln in text.splitlines()])
    return text


def remove_devanagari_runs(text: str) -> str:
    """Replace runs of Indic script characters with a single space."""
    if not text:
        return text
    return re.sub(r"[\u0900-\u0D7F]+", " ", text)


def remove_hindi_characters(text: str) -> str:
    """Backward-compatible alias that removes Devanagari / Indic characters.

    Existing modules (e.g., extractors) import this by name, so we keep
    it as a thin wrapper around `remove_devanagari_runs`.
    """
    if not text:
        return text
    return remove_devanagari_runs(text)


def stage1_character_cleaning(
    text: str, use_ftfy: bool = True, transliterate: bool = False, debug: bool = False
) -> str:
    """Stage 1: Character cleaning & normalization.

    - Unescape HTML entities
    - Remove GLYPH artifacts (safer regex)
    - Replace unknown replacement characters
    - Optionally run ftfy.fix_text and unidecode transliteration
    """
    if not text:
        return text

    out = unescape_html_entities(text)

    # Safer GLYPH removal: remove GLYPH<...> variants and escaped forms
    out = re.sub(r"GLYPH\s*(?:<[^>]*>|&lt;[^&]*&gt;)", " ", out)
    # Remove standalone <c=...> and escaped forms
    out = re.sub(r"<c=[^>]*>", " ", out)
    out = re.sub(r"&lt;c=[^&]*&gt;", " ", out)

    # Remove embedded font references and stray control sequences
    out = re.sub(r"/QOD[A-Za-z0-9+\-_.]+", " ", out)

    # Remove common replacement glyphs and control placeholders
    out = out.replace("\ufffd", " ").replace("\ufffd", " ")
    out = out.replace("�", " ").replace("□", " ")

    # ftfy to fix mojibake/encoding issues
    if use_ftfy:
        try:
            import ftfy

            out = ftfy.fix_text(out)
        except Exception:
            if debug:
                print("[stage1] ftfy not available")

    # Optional transliteration to ascii for noisy characters
    if transliterate:
        try:
            from unidecode import unidecode

            out = unidecode(out)
        except Exception:
            if debug:
                print("[stage1] unidecode not available")

    # Final whitespace normalization for stage
    out = normalize_whitespace(out)
    if debug:
        print("[stage1] length after stage1:", len(out))
    return out


def stage2_structure_recovery(
    text: str, dehyphenate: bool = True, debug: bool = False
) -> str:
    """Stage 2: Fix line breaks, dehyphenate and collapse spurious whitespace."""
    if not text:
        return text

    out = text

    # Dehyphenation at line breaks: 'exam-\nple' -> 'example'
    if dehyphenate:
        # Rule based: join hyphenated words at line breaks
        out = re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", out)
        # Also merge hyphen followed by newline and no space
        out = re.sub(r"-\n", "", out)
        # If dehyphen module available, apply it to words
        try:
            from dehyphen import dehyphen_text as _dh

            out = _dh(out)
        except Exception:
            if debug:
                print("[stage2] dehyphen module not available; applied basic rules")

    # Now collapse multiple spaces but preserve double newlines as paragraph markers
    # First normalize newlines
    out = out.replace("\r\n", "\n").replace("\r", "\n")

    # Remove single newlines that are OCR artifacts: heuristic - if line doesn't end with punctuation, join
    lines = out.split("\n")
    merged_lines = []
    buf = ""
    for ln in lines:
        if not ln.strip():
            if buf:
                merged_lines.append(buf.strip())
                buf = ""
            merged_lines.append("")
            continue
        if buf == "":
            buf = ln.strip()
        else:
            # If previous line ends with punctuation, treat as paragraph break
            if re.search(r"[\.|\\?|!:\"\-]$", buf):
                merged_lines.append(buf.strip())
                buf = ln.strip()
            else:
                buf = buf + " " + ln.strip()
    if buf:
        merged_lines.append(buf.strip())

    out = "\n\n".join([l for l in merged_lines])

    # Final whitespace normalization
    out = normalize_whitespace(out)
    if debug:
        print("[stage2] length after stage2:", len(out))
    return out


def remove_hindi_prefix_until_slash(text: str, debug: bool = False) -> str:
    """Remove Hindi (Devanagari) prefix segments that appear before a '/' marker.

    This operates globally: any run that starts with an Indic char up to the next '/' (inclusive)
    will be removed, leaving the English portion after the '/'. It also tolerates common
    GLYPH artifacts that precede the Hindi run.
    """
    if not text:
        return text

    # Match optional leading GLYPH fragments, then a Devanagari char, up to the first '/' (inclusive)
    pattern = re.compile(
        "(?:GLYPH[^\\n]*?)?[\\u0900-\\u0D7F][^/]*?/\\s*", flags=re.UNICODE
    )

    def _repl(m):
        if debug:
            s = m.group(0).replace("\n", "\\n")
            print(
                f"[remove_hindi_prefix] removing match at {m.start()}: '{s[:60].strip()}...'"
            )
        return ""

    new_text, nsubs = pattern.subn(_repl, text)
    if debug:
        print(f"[remove_hindi_prefix] total removals: {nsubs}")
    return new_text


def stage3_ocr_post_correction(
    text: str, method: str = None, debug: bool = False
) -> str:
    """Stage 3: Optional DL-based post-correction (pluggable).

    method: 'symspell' or 'byt5' or None. Each is attempted only if libs/models exist.
    """
    if not text or not method:
        return text

    out = text
    if method == "symspell":
        try:
            from symspellpy import SymSpell

            # Basic configuration - requires a word frequency file to be most effective
            sym = SymSpell(max_dictionary_edit_distance=2, prefix_length=7)
            # Typically you would load a freq dictionary: sym.load_dictionary('freq.txt', term_index=0, count_index=1)
            # If no dictionary present, skip
            if debug:
                print(
                    "[stage3] symspell loaded, but no dictionary configured - skipping"
                )
            return out
        except Exception:
            if debug:
                print("[stage3] symspellpy not available")
            return out

    if method == "byt5":
        try:
            from transformers import AutoTokenizer, AutoModelForSeq2SeqLM

            model_name = "google/byt5-small"
            tokenizer = AutoTokenizer.from_pretrained(model_name)
            model = AutoModelForSeq2SeqLM.from_pretrained(model_name)

            # Chunk text into smaller segments to avoid OOM
            max_input = 2048
            parts = [out[i : i + max_input] for i in range(0, len(out), max_input)]
            corrected = []
            for p in parts:
                inputs = tokenizer(
                    p, return_tensors="pt", truncation=True, max_length=2048
                )
                gen = model.generate(**inputs, max_length=2048)
                corrected.append(tokenizer.decode(gen[0], skip_special_tokens=True))
            out = "\n".join(corrected)
            if debug:
                print("[stage3] byt5 correction applied")
            return out
        except Exception as e:
            if debug:
                print("[stage3] byt5 not available or failed:", e)
            return out

    return out


def repair_markdown_tables(text: str, debug: bool = False) -> str:
    """Robustly detect and repair markdown tables.

    - Skips separator-only lines (pipes/dashes)
    - Merges and normalizes table rows
    - Pads rows to consistent column counts, and renders a clean markdown table
    """
    if not text:
        return text

    lines = text.split("\n")
    out_lines = []
    i = 0
    while i < len(lines):
        ln = lines[i]
        if "|" in ln and ln.strip().count("|") >= 1:
            # start of a potential table block
            table_lines = []
            while i < len(lines) and "|" in lines[i]:
                table_lines.append(lines[i])
                i += 1

            # Filter out pure separator/noise lines (only pipes/dashes/colons/spaces)
            filtered = []
            for r in table_lines:
                s = r.strip()
                if re.match(r"^[\|\s\-_:]+$", s):
                    continue
                filtered.append(r)

            if not filtered:
                # nothing meaningful; skip this block
                if debug:
                    print("[tables] Skipped separator-only block")
                continue

            # Parse rows
            rows = []
            for r in filtered:
                rr = r.strip()
                if rr.startswith("|") and rr.endswith("|"):
                    rr = rr[1:-1]
                cells = [c.strip() for c in rr.split("|")]
                # skip empty single-cell rows
                if len(cells) == 1 and cells[0] == "":
                    continue
                rows.append(cells)

            if not rows:
                continue

            max_cols = max(len(r) for r in rows)
            # pad rows
            for r in rows:
                while len(r) < max_cols:
                    r.append("")

            # compute column widths
            widths = [0] * max_cols
            for r in rows:
                for idx, c in enumerate(r):
                    widths[idx] = max(widths[idx], len(c))

            # render header (first row) and separator
            header = (
                "| "
                + " | ".join(
                    (rows[0][idx] or "").ljust(widths[idx]) for idx in range(max_cols)
                )
                + " |"
            )
            sep = (
                "| "
                + " | ".join("-" * max(3, widths[idx]) for idx in range(max_cols))
                + " |"
            )
            out_lines.append(header)
            out_lines.append(sep)

            for r in rows[1:]:
                out_lines.append(
                    "| "
                    + " | ".join(
                        (r[idx] or "").ljust(widths[idx]) for idx in range(max_cols)
                    )
                    + " |"
                )

            if debug:
                print(
                    f"[tables] Repaired table with {len(rows)} rows and {max_cols} cols"
                )
        else:
            out_lines.append(ln)
            i += 1
    return "\n".join(out_lines)


def stage4_markdown_validation(text: str, debug: bool = False) -> str:
    """Run final markdown-level fixes: repair tables and normalize headings/lists."""
    out = text
    out = repair_markdown_tables(out, debug=debug)

    # Basic header normalization: ensure single space after '#'s
    out = re.sub(
        r"^(#{1,6})\s*(.*?)\s*$",
        lambda m: f"{m.group(1)} {m.group(2).strip()}",
        out,
        flags=re.M,
    )

    # Normalize bulleted lists - ensure a space after '-' or '*'
    out = re.sub(r"^(\s*[-\*])\s*(\S)", r"\1 \2", out, flags=re.M)

    # Optionally pass through markdown-it-py to ensure parseability (if installed)
    try:
        from markdown_it import MarkdownIt

        md = MarkdownIt()
        # Just parse to ensure there are no catastrophic failures; we don't re-render
        _ = md.parse(out)
        if debug:
            print("[stage4] markdown-it parsed document")
    except Exception:
        if debug:
            print("[stage4] markdown-it not available")

    return out


def clean_docling_full(
    text: str,
    use_ftfy: bool = True,
    transliterate: bool = False,
    dehyphenate: bool = True,
    dl_method: str = None,
    remove_hindi_prefix: bool = False,
    debug: bool = False,
) -> str:
    """Full staged cleaning pipeline combining the above stages.

    - remove_hindi_prefix: when True, removes the Hindi header block up to the first '/' (useful for GeM headers)
    """
    if not text:
        return text

    out = text
    if debug:
        print("[pipeline] Starting full cleaning pipeline")

    # Stage 1
    out = stage1_character_cleaning(
        out, use_ftfy=use_ftfy, transliterate=transliterate, debug=debug
    )

    # Optional: remove the Hindi prefix until the slash marker
    if remove_hindi_prefix:
        out = remove_hindi_prefix_until_slash(out, debug=debug)

    # Stage 2
    out = stage2_structure_recovery(out, dehyphenate=dehyphenate, debug=debug)

    # Stage 3 (DL correction)
    if dl_method:
        out = stage3_ocr_post_correction(out, method=dl_method, debug=debug)

    # Stage 4: markdown validation & table repair
    out = stage4_markdown_validation(out, debug=debug)

    if debug:
        print("[pipeline] Full cleaning pipeline complete")
    return out


# Backwards-compatible wrapper
def preprocess_docling_md(
    text: str,
    remove_hindi: bool = True,
    remove_glyphs: bool = True,
    debug: bool = False,
) -> str:
    """Backward-compatible wrapper for older callers.

    - remove_hindi maps to the new `remove_hindi_prefix` option in `clean_docling_full`.
    - remove_glyphs is presently handled by stage1 defaults.
    """
    # Map previous options -> new pipeline defaults
    return clean_docling_full(
        text,
        use_ftfy=True,
        transliterate=False,
        dehyphenate=True,
        dl_method=None,
        remove_hindi_prefix=remove_hindi,
        debug=debug,
    )
