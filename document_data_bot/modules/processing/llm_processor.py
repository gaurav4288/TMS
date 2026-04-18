"""
LLM Extraction Engine - 4-PHASE PIPELINE
Schema-guided tender field extraction with confidence scoring
"""

import json
import re
from typing import Any, Dict, Optional, List
from dataclasses import dataclass, asdict
from datetime import datetime

from document_data_bot.modules.llm_helper import create_ollama_llm
from document_data_bot import constants
from document_data_bot.modules.processing.text_preprocessing import (
    preprocess_tender_text,
    TenderTextPreprocessor,
)
from document_data_bot.modules.processing.validation import (
    safe_validate,
    validate_and_clean_data,
    PYDANTIC_AVAILABLE,
)
from pydantic import BaseModel


@dataclass
class ExtractedField:
    value: Any
    confidence: float  # 0.0 to 1.0
    source: str  # 'llm', 'regex', 'fallback'
    extraction_method: str = ""


@dataclass
class ExtractedTenderSchema:
    tender_number: ExtractedField
    title: ExtractedField
    source_portal: ExtractedField
    opening_date: ExtractedField
    closing_date: ExtractedField
    state: ExtractedField
    pincode: ExtractedField
    address: ExtractedField
    emd_value: ExtractedField
    tender_value: ExtractedField
    value_derived_through_emd: ExtractedField
    eligibility: ExtractedField
    year_of_experience: ExtractedField
    past_performance: ExtractedField
    oem_collaboration: ExtractedField
    data_points_oem: ExtractedField
    minimum_turnover: ExtractedField
    profitability_bidder: ExtractedField
    other_financial_criteria: ExtractedField
    cash_rich: ExtractedField
    pre_bid_meeting_details: ExtractedField
    delivery_timeline: ExtractedField
    location_of_delivery: ExtractedField
    payment_terms: ExtractedField
    mii_preference: ExtractedField
    documents_required: ExtractedField
    supply: ExtractedField
    installation: ExtractedField
    maintainance: ExtractedField
    service: ExtractedField
    msme_startup_exemption: ExtractedField
    issuing_body: ExtractedField
    description: ExtractedField

    def to_values(self) -> Dict[str, Any]:
        result = {}
        for field_name, field_value in asdict(self).items():
            if isinstance(field_value, dict) and "value" in field_value:
                result[field_name] = field_value["value"]
            else:
                result[field_name] = field_value
        return result


class LLMExtractionEngine:
    """LLM-based tender field extraction"""

    def __init__(
        self,
        model_name: str = None,
        temperature: float = 0.0,
        backend: str = "langchain",
        use_fallbacks: bool = True,
    ):
        self.model_name = model_name or constants.OLLAMA_MODEL_NAME
        self.backend = backend
        self.llm = create_ollama_llm(
            model=self.model_name,
            backend=backend,
            temperature=temperature,
            request_timeout=120,
        )
        self.use_fallbacks = use_fallbacks
        self.preprocessor = TenderTextPreprocessor()
        print(f"  [LLM] Using model: {self.model_name}")

    def _remove_json_comments(self, json_str: str) -> str:
        """Remove JavaScript-style comments from JSON string."""
        result = []
        i = 0
        in_string = False
        escape_next = False

        while i < len(json_str):
            ch = json_str[i]

            if escape_next:
                result.append(ch)
                escape_next = False
                i += 1
                continue

            if ch == "\\":
                result.append(ch)
                escape_next = True
                i += 1
                continue

            if ch == '"':
                result.append(ch)
                in_string = not in_string
                i += 1
                continue

            if not in_string and ch == "/" and i + 1 < len(json_str):
                next_ch = json_str[i + 1]
                # Single-line comment
                if next_ch == "/":
                    i += 2
                    while i < len(json_str) and json_str[i] not in "\n\r":
                        i += 1
                    continue
                # Multi-line comment
                if next_ch == "*":
                    i += 2
                    while i + 1 < len(json_str) and not (
                        json_str[i] == "*" and json_str[i + 1] == "/"
                    ):
                        i += 1
                    i += 2
                    continue

            result.append(ch)
            i += 1

        return "".join(result)

    def _sanitize_json_str(self, s: str) -> str:
        """Sanitize a raw JSON-like string produced by an LLM."""
        if not s:
            return s

        s = s.replace("\r\n", "\n").replace("\r", "\n")

        def _escape_ctrl(m):
            ch = m.group()
            if ch == "\n":
                return " "
            if ch == "\t":
                return " "
            return "\\u%04x" % ord(ch)

        s = re.sub(r"[\x00-\x1f\x7f]", _escape_ctrl, s)

        def escape_special_in_strings(match):
            content = match.group(0)
            content = content.replace("&", r"\u0026")
            content = content.replace("<", r"\u003c")
            content = content.replace(">", r"\u003e")
            return content

        s = re.sub(r'"[^"]*"', escape_special_in_strings, s)

        start = s.find("{")
        if start == -1:
            return s

        depth = 0
        last_balanced = -1
        in_string = False
        escape_next = False

        for i in range(start, len(s)):
            ch = s[i]

            if escape_next:
                escape_next = False
                continue

            if ch == "\\":
                escape_next = True
                continue

            if ch == '"':
                in_string = not in_string
                continue

            if not in_string:
                if ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth == 0:
                        last_balanced = i

        if last_balanced != -1:
            s = s[start : last_balanced + 1]
        else:
            s = s[start:]

        return s

    def _extract_json_from_response(self, response: str) -> Optional[Dict[str, Any]]:
        """Try multiple strategies to extract JSON from LLM response."""
        if not response:
            return None

        # Strategy 1: Find JSON object with curly braces
        json_match = re.search(r"\{[\s\S]*\}", response)
        if json_match:
            try:
                json_str = json_match.group()
                json_str = self._remove_json_comments(json_str)
                json_str = self._sanitize_json_str(json_str)
                try:
                    return json.loads(json_str)
                except (json.JSONDecodeError, ValueError) as e:
                    print(f"  [DEBUG] Strategy1 JSON parsing failed: {str(e)[:100]}")
                    try:
                        import os

                        os.makedirs("output/json_parse_failures", exist_ok=True)
                        ts = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
                        raw_path = os.path.join(
                            "output/json_parse_failures", f"raw_{ts}.txt"
                        )
                        clean_path = os.path.join(
                            "output/json_parse_failures", f"sanitized_{ts}.txt"
                        )
                        with open(
                            raw_path, "w", encoding="utf-8", errors="replace"
                        ) as rf:
                            rf.write(response[:5000])
                        with open(
                            clean_path, "w", encoding="utf-8", errors="replace"
                        ) as cf:
                            cf.write(json_str[:5000])
                        print(f"  [DEBUG] Dumped to: {raw_path}")
                    except Exception as dump_e:
                        print(f"  [DEBUG] Dump failed: {dump_e}")
            except Exception:
                pass

        # Strategy 2: Look for markdown code block
        markdown_match = re.search(r"```(?:json)?\s*(\{[\s\S]*?\})\s*```", response)
        if markdown_match:
            try:
                json_str = markdown_match.group(1)
                json_str = self._remove_json_comments(json_str)
                json_str = self._sanitize_json_str(json_str)
                try:
                    return json.loads(json_str)
                except (json.JSONDecodeError, ValueError) as e:
                    print(f"  [DEBUG] Strategy2 JSON parsing failed: {str(e)[:100]}")
            except Exception:
                pass

        # Strategy 3: Try to parse entire response as JSON
        try:
            resp_sanitized = self._sanitize_json_str(
                self._remove_json_comments(response)
            )
            return json.loads(resp_sanitized)
        except (json.JSONDecodeError, ValueError) as e:
            print(
                f"  [DEBUG] Strategy3 full-response JSON parsing failed: {str(e)[:100]}"
            )
            pass

        # Strategy 4: Parse numbered list format
        try:
            data = {}
            patterns = [
                r"\d+\.\s*(\w+):\s*(.+?)(?=\n\d+\.|$)",
                r"(\w+):\s*(.+?)(?=\n\w+:|$)",
            ]

            for pattern in patterns:
                matches = re.findall(pattern, response, re.MULTILINE | re.DOTALL)
                if matches:
                    for key, value in matches:
                        key = key.strip()
                        value = value.strip().replace("\n", " ").strip()
                        if value.lower() in ["null", "none", "n/a", ""]:
                            data[key] = None
                        else:
                            data[key] = value

                    if data:
                        print(
                            f"  [DEBUG] Strategy4 extracted {len(data)} fields from numbered list"
                        )
                        return data
        except Exception:
            pass

        # Strategy 5: Clean up common issues and retry
        cleaned = response.strip()
        cleaned = re.sub(r"^```json\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)

        json_match = re.search(r"\{[\s\S]*\}", cleaned)
        if json_match:
            try:
                json_str = json_match.group()
                json_str = self._remove_json_comments(json_str)
                return json.loads(json_str)
            except (json.JSONDecodeError, ValueError):
                pass

        # Strategy 6: Extract key-value pairs from text
        print(f"  [DEBUG] Attempting Strategy6 manual extraction...")
        try:
            data = {}
            pattern = r'"?(\w+)"?\s*:\s*(.+?)(?=,\s*"?\w+"?\s*:|,\s*}|}|\Z)'
            matches = re.findall(pattern, response, re.DOTALL | re.MULTILINE)

            if matches:
                for key, value in matches:
                    key = key.strip()
                    value = value.strip().rstrip(",").strip()

                    if not key:
                        continue

                    try:
                        if value.lower() in ["null", "none", "n/a"]:
                            data[key] = None
                        elif value.lower() == "true":
                            data[key] = True
                        elif value.lower() == "false":
                            data[key] = False
                        elif value.startswith('"') and value.endswith('"'):
                            data[key] = value[1:-1].replace('\\"', '"')
                        elif value.startswith("["):
                            try:
                                clean_array = re.sub(r'(?<!\\)"', '"', value)
                                data[key] = json.loads(clean_array)
                            except (json.JSONDecodeError, ValueError):
                                data[key] = value
                        elif value.startswith("{"):
                            try:
                                data[key] = json.loads(value)
                            except (json.JSONDecodeError, ValueError):
                                data[key] = value
                        else:
                            try:
                                if "." in value:
                                    data[key] = float(value)
                                else:
                                    data[key] = int(value)
                            except (ValueError, TypeError):
                                data[key] = value
                    except Exception as ve:
                        data[key] = value

                if data:
                    print(
                        f"  [DEBUG] Strategy6 extracted {len(data)} fields from malformed JSON"
                    )
                    return data
        except Exception as e:
            print(f"  [DEBUG] Strategy6 manual extraction failed: {str(e)[:100]}")

        return None

    def extract(
        self, text: str, filename: str = "document", progress_callback=None
    ) -> ExtractedTenderSchema:
        """Extract tender schema with retry logic.

        All phases (1, 2, 3) run independently on each retry attempt.
        """
        cleaned_text = preprocess_tender_text(text)

        if not cleaned_text:
            print("  [WARN] No text available after preprocessing.")
            return self._create_empty_schema("llm")

        max_retries = 1  # initial attempt + one retry
        retry_fields = [
            "tender_number",
            "opening_date",
            "closing_date",
        ] + self._get_phase2_field_names()
        best_result = None
        best_filled = -1
        final_result = None

        for attempt in range(1, max_retries + 1):
            print(f"\n  [EXTRACTION] Attempt {attempt}/{max_retries}")
            result = self._extract_internal(
                cleaned_text,
                filename,
                progress_callback,
                preprocessed=True,
            )

            filled_retry_fields = self._count_phase_filled_fields(result, retry_fields)
            if filled_retry_fields > best_filled:
                best_filled = filled_retry_fields
                best_result = result

            missing_retry_fields = [
                field_name
                for field_name in retry_fields
                if not self._has_value(getattr(result, field_name).value)
            ]

            if not missing_retry_fields:
                print(f"  [EXTRACTION] ✓ Success on attempt {attempt}")
                final_result = result
                break

            print(
                f"  [EXTRACTION] ⚠ Missing retriable fields: {len(missing_retry_fields)}"
            )

            if attempt < max_retries:
                print(
                    f"  [EXTRACTION] Retrying extraction ({attempt}/{max_retries})..."
                )
            else:
                print("  [EXTRACTION] Max retries reached. Using best result.")
                final_result = best_result or result
                break

        if final_result is None:
            final_result = best_result or self._create_empty_schema("llm")
        # Validate output before returning
        if PYDANTIC_AVAILABLE:
            values = final_result.to_values()
            cleaned_values, errors = validate_and_clean_data(values)
            if errors:
                print(
                    f"  [Validation] {len(errors)} validation issue(s) detected and logged"
                )

        return final_result

    def _extract_internal(
        self,
        text: str,
        filename: str = "document",
        progress_callback=None,
        preprocessed: bool = False,
    ) -> ExtractedTenderSchema:
        """Internal extraction logic with 3-phase pipeline (Phase 1 merged with Phase 2)"""
        print("  LLM extracting tender metadata with 3-phase pipeline...")

        cleaned_text = text if preprocessed else preprocess_tender_text(text)

        if not cleaned_text:
            print("  [WARN] No text available after preprocessing.")
            return self._create_empty_schema("llm")

        # Initialize empty schema
        final_schema = self._create_empty_schema("llm")

        # PHASE 1 (MERGED): Extract critical identifiers + core fields
        if progress_callback:
            progress_callback("phase1")

        print(
            f"\n  [PHASE 1] Extracting critical identifiers + core fields (20 fields)..."
        )
        phase1_schema = self._extract_phase1_comprehensive(cleaned_text, filename)
        print(f"  [PHASE 1] ✓ tender_number: {phase1_schema.tender_number.value}")
        print(f"  [PHASE 1] ✓ opening_date: {phase1_schema.opening_date.value}")
        print(f"  [PHASE 1] ✓ closing_date: {phase1_schema.closing_date.value}")

        self._merge_phase_results(final_schema, phase1_schema)
        phase1_filled = self._count_phase_filled_fields(
            phase1_schema, self._get_phase1_field_names()
        )
        print(f"  [PHASE 1] ✓ Extracted {phase1_filled}/20 comprehensive fields")

        if progress_callback:
            progress_callback("phase2")
        # PHASE 2 (was Phase 3): Extract detailed fields
        print(f"\n  [PHASE 2] Extracting detailed fields (11 fields)...")
        phase2_schema = self._extract_phase2_detailed_fields(cleaned_text, filename)
        self._merge_phase_results(final_schema, phase2_schema)
        phase2_filled = self._count_phase_filled_fields(
            phase2_schema, self._get_phase2_field_names()
        )
        print(f"  [PHASE 2] ✓ Extracted {phase2_filled}/11 detailed fields")

        if progress_callback:
            progress_callback("phase3")
        # PHASE 3 (was Phase 4): Retry pass for missing fields from Phase 1 and Phase 2
        print(f"\n  [PHASE 3] Retry pass for missing fields...")
        phase3_schema = self._extract_phase3_retry(cleaned_text, final_schema, filename)
        self._merge_phase_results(final_schema, phase3_schema)
        phase3_recovered = self._count_phase_filled_fields(
            phase3_schema,
            self._get_phase1_field_names() + self._get_phase2_field_names(),
        )
        print(f"  [PHASE 3] ✓ Recovered {phase3_recovered} additional fields")

        # Apply regex fallbacks
        if self.use_fallbacks:
            final_schema = self._apply_fallbacks(final_schema, cleaned_text)

        # Normalize dates
        final_schema = self._normalize_dates(final_schema)

        # Derive tender_value from EMD if needed
        try:
            tender_val = None
            emd_val = None

            if final_schema.tender_value.value:
                tender_val = float(
                    str(final_schema.tender_value.value).replace(",", "")
                )

            if final_schema.emd_value.value:
                emd_val = float(str(final_schema.emd_value.value).replace(",", ""))

            if (not tender_val or tender_val <= emd_val * 5) and emd_val:
                derived_value = int(emd_val * 20)
                final_schema.tender_value = ExtractedField(
                    value=str(derived_value),
                    confidence=0.7,
                    source="derived",
                    extraction_method="EMD * 20",
                )
                final_schema.value_derived_through_emd = ExtractedField(
                    value=True, confidence=1.0, source="derived"
                )
                print(f"  [INFO] Derived tender_value from EMD: {derived_value:,}")
        except (ValueError, TypeError) as e:
            print(f"  [WARNING] Could not derive tender_value from EMD: {e}")

        self._calculate_confidence(final_schema)
        total_filled = self._count_filled_fields(final_schema)
        print(f"\n  [EXTRACTION COMPLETE] Total fields filled: {total_filled}/32")
        return final_schema

    def _normalize_dates(self, schema: ExtractedTenderSchema) -> ExtractedTenderSchema:
        """Convert dates to PostgreSQL-compatible format (YYYY-MM-DD HH:MM:SS)"""
        date_fields = ["closing_date"]

        for field_name in date_fields:
            field = getattr(schema, field_name)
            if field.value:
                normalized = self._parse_and_format_date(field.value)
                if normalized:
                    field.value = normalized
                    print(f"  [DATE] Normalized {field_name}: {normalized}")
                else:
                    print(
                        f"  [DATE WARNING] Could not parse {field_name}: {field.value}"
                    )
                    field.value = None
                    field.confidence = 0.0

        return schema

    def _parse_and_format_date(self, date_str: str) -> Optional[str]:
        """Parse various date formats and return PostgreSQL-compatible format"""
        if not date_str or not isinstance(date_str, str):
            return None

        date_str = date_str.strip()

        date_formats = [
            "%d-%m-%Y %H:%M:%S",
            "%d-%m-%Y %H:%M",
            "%d-%m-%Y",
            "%d/%m/%Y %H:%M:%S",
            "%d/%m/%Y %H:%M",
            "%d/%m/%Y",
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%d %H:%M",
            "%Y-%m-%d",
            "%d.%m.%Y %H:%M:%S",
            "%d.%m.%Y",
            "%d %B %Y",
            "%d %b %Y",
            "%B %d, %Y",
        ]

        for fmt in date_formats:
            try:
                dt = datetime.strptime(date_str, fmt)
                return dt.strftime("%Y-%m-%d %H:%M:%S")
            except ValueError:
                continue

        patterns = [
            r"(\d{1,2})[/-](\d{1,2})[/-](\d{4})\s+(\d{1,2}):(\d{2}):(\d{2})",
            r"(\d{1,2})[/-](\d{1,2})[/-](\d{4})\s+(\d{1,2}):(\d{2})",
            r"(\d{1,2})[/-](\d{1,2})[/-](\d{4})",
        ]

        for pattern in patterns:
            match = re.search(pattern, date_str)
            if match:
                try:
                    groups = match.groups()
                    if len(groups) == 6:
                        day, month, year, hour, minute, second = groups
                        dt = datetime(
                            int(year),
                            int(month),
                            int(day),
                            int(hour),
                            int(minute),
                            int(second),
                        )
                    elif len(groups) == 5:
                        day, month, year, hour, minute = groups
                        dt = datetime(
                            int(year), int(month), int(day), int(hour), int(minute), 0
                        )
                    elif len(groups) == 3:
                        day, month, year = groups
                        dt = datetime(int(year), int(month), int(day), 0, 0, 0)

                    return dt.strftime("%Y-%m-%d %H:%M:%S")
                except (ValueError, TypeError):
                    continue

        return None

    def _extract_phase1_comprehensive(
        self, text: str, filename: str
    ) -> ExtractedTenderSchema:
        """Phase 1 (MERGED): Extract critical identifiers + core fields (20 fields total)."""
        prompt = f"""You are extracting critical tender fields from an Indian government tender document.

===== DOCUMENT TEXT =====
{text[:8000]}
===== END DOCUMENT =====

Extract ALL these 20 fields. Use null if truly not present:

1. tender_number: Tender/NIT/Bid reference number (MAX 255 chars)
2. opening_date: Bid opening date in YYYY-MM-DD HH:MM:SS format (use 00:00:00 if time not specified)
3. closing_date: The "Bid Submission Deadline" or "Closing Date" (YYYY-MM-DD HH:MM:SS format)
4. title: The exact tender title/subject (MAX 500 chars)
5. source_portal: Portal name (e.g., GeM, IREPS, CPPP, State portal) (MAX 255 chars)
6. state: Indian state name (MAX 255 chars)
7. pincode: 6-digit postal/PIN code ONLY
8. emd_value: Earnest Money Deposit - ONLY numbers (remove Rs., INR, commas)
9. tender_value: Estimated contract value - ONLY numbers
10. minimum_turnover: Minimum annual turnover - ONLY numbers
11. cash_rich: Is issuing body cash rich? (true/false)
12. year_of_experience: Years of experience required (MAX 255 chars)
13. oem_collaboration: OEM authorization required? (true/false)
14. msme_startup_exemption: MSME/startup exemptions (true/false)
15. issuing_body: Department/organization issuing tender (MAX 500 chars)
16. delivery_timeline: Project completion timeline (e.g., "12 months") (MAX 255 chars)
17. mii_preference: Make in India preference - Local content/Class-I/Class-II? (true/false)
18. supply: Supply of goods/material included? (true/false)
19. installation: Installation/setup/commissioning included? (true/false)
20. maintainance: Maintenance/warranty/support included? (true/false)
21. service: Ongoing service/support/training included? (true/false)

CRITICAL RULES:
- closing_date: Convert to YYYY-MM-DD HH:MM:SS (use 00:00:00 if time not specified)
- pincode: MUST be 6 digits ONLY
- Numbers: Extract digits only (remove Rs., INR, commas, lakhs, crores)
- Boolean fields: true or false only
- null: Use only when field is truly absent

Return ONLY valid JSON:
{{
  "tender_number": "value or null",
  "opening_date": "YYYY-MM-DD HH:MM:SS or null",
  "closing_date": "YYYY-MM-DD HH:MM:SS or null",
  "title": "",
  "source_portal": "",
  "state": "",
  "pincode": "",
  "emd_value": "",
  "tender_value": "",
  "minimum_turnover": "",
  "cash_rich": false,
  "year_of_experience": "",
  "oem_collaboration": false,
  "msme_startup_exemption": false,
  "issuing_body": "",
  "delivery_timeline": "",
  "mii_preference": false,
  "supply": false,
  "installation": false,
  "maintainance": false,
  "service": false
}}

IMPORTANT:
- Output must start with {{ and end with }}
- Do NOT include any extra text before or after JSON
"""

        try:
            print(
                f"  [PHASE 1] Invoking LLM for comprehensive extraction (20 fields)..."
            )
            response = self.llm.invoke(prompt).strip()
            data = self._extract_json_from_response(response)

            if data:
                print(f"  [PHASE 1] Extracted raw data with {len(data)} fields")

                # Fix malformed dates
                try:
                    if "closing_date" in data and data["closing_date"]:
                        date_val = str(data["closing_date"]).strip()
                        if len(date_val) > 10:
                            date_val = date_val[:10] + " " + date_val[10:]
                        data["closing_date"] = date_val
                except Exception as e:
                    print(f"  [PHASE 1 WARN] Date fix failed: {e}")

                schema = self._create_empty_schema("llm")
                for field_name in self._get_phase1_field_names():
                    if field_name in data:
                        setattr(
                            schema,
                            field_name,
                            self._build_field(data[field_name], "llm_phase1"),
                        )
                return schema
            else:
                print(f"  [PHASE 1 WARN] Could not extract JSON from LLM response")
                return self._create_empty_schema("llm")
        except Exception as exc:
            print(f"  [PHASE 1 ERROR] Extraction failed: {str(exc)[:100]}")
            return self._create_empty_schema("llm")

    def _extract_phase2_detailed_fields(
        self, text: str, filename: str
    ) -> ExtractedTenderSchema:
        """Phase 2 (was Phase 3): Extract detailed tender fields (11 fields)."""
        prompt = f"""You are extracting detailed fields from an Indian government tender document.

===== DOCUMENT TEXT =====
{text}
===== END DOCUMENT =====

Extract the following 11 fields. Use null if truly not present:

1. address: Complete address with building, street, city (MAX 500 chars)
2. profitability_bidder: Profitability/net worth requirements (MAX 255 chars)
3. other_financial_criteria: Other financial eligibility - net worth, working capital (array of strings)
4. eligibility: Eligibility criteria - Extract all stated requirements verbatim (array of strings)
5. past_performance: Past performance requirements (MAX 500 chars)
6. data_points_oem: OEM authorization/collaboration requirements. Look for OEM clauses, manufacturer authorization letters, OEM tie-ups, Type Test Certificates from OEM (string - can be long, capture all details)
7. description: scope of work/project description.
8. pre_bid_meeting_details: Pre-bid meeting date, time, location / Pre Bid Venue (string)
9. location_of_delivery: Delivery/installation/project site location. Look for "Place of Delivery", "Delivery Location", "Site Address", "Project Location", "Installation Address" (string)
10. payment_terms: Payment schedule and terms. Look for "Payment Terms", "Payment Schedule", "Payment Milestones", advance payment %, payment on delivery, payment after installation, retention money (string - capture full payment breakdown)
11. documents_required: Required documents (array of strings)

CRITICAL RULES:
- For description: Extract the main scope of work narrative.
- For location_of_delivery: Can be an address, district, state, or facility name
- For payment_terms: Include percentages and milestones (e.g., "30% advance, 60% on delivery, 10% after installation")
- For data_points_oem: Include OEM certificate requirements, authorization letters, tie-up requirements
- Arrays: Return as JSON arrays with multiple items if present
- If you exceed MAX chars for string fields, truncate intelligently but retain key info
- null: Use ONLY when field is genuinely absent (not just because it's hard to find)
- Preserve exact wording for eligibility criteria and documents_required
- infomation should be concise but comprehensive, capturing all relevant details for each field

Return ONLY valid JSON:
{{
  "address": "",
  "profitability_bidder": "",
  "other_financial_criteria": [],
  "eligibility": [],
  "past_performance": "",
  "data_points_oem": "",
  "description": "",
  "pre_bid_meeting_details": "",
  "location_of_delivery": "",
  "payment_terms": "",
  "documents_required": []
}}

IMPORTANT:
- Output must start with {{ and end with }}
- Do NOT include any extra text before or after the JSON
"""

        try:
            print(f"  [PHASE 2] Invoking LLM for detailed fields extraction...")
            response = self.llm.invoke(prompt).strip()
            data = self._extract_json_from_response(response)

            if data:
                schema = self._create_empty_schema("llm")
                for field_name in self._get_phase2_field_names():
                    if field_name in data:
                        setattr(
                            schema,
                            field_name,
                            self._build_field(data[field_name], "llm_phase2"),
                        )
                return schema
            else:
                print(f"  [PHASE 2 WARN] Could not extract JSON from LLM response")
                return self._create_empty_schema("llm")
        except Exception as exc:
            print(f"  [PHASE 2 ERROR] Extraction failed: {str(exc)[:100]}")
            return self._create_empty_schema("llm")

    def _extract_phase3_retry(
        self, text: str, current_schema: ExtractedTenderSchema, filename: str
    ) -> ExtractedTenderSchema:
        """Phase 3 (was Phase 4): Retry pass for missing fields from Phase 1 and Phase 2."""
        # Identify missing fields
        missing_fields = []
        all_phase_fields = list(
            dict.fromkeys(
                self._get_phase1_field_names() + self._get_phase2_field_names()
            )
        )

        for field_name in all_phase_fields:
            field = getattr(current_schema, field_name)
            if not self._has_value(field.value):
                missing_fields.append(field_name)

        if not missing_fields:
            print(f"  [PHASE 3] No missing fields, skipping retry")
            return self._create_empty_schema("llm")

        print(
            f"  [PHASE 3] Retrying {len(missing_fields)} missing fields: {', '.join(missing_fields[:5])}{'...' if len(missing_fields) > 5 else ''}"
        )

        # Build focused prompt for missing fields only
        field_descriptions = {
            "tender_number": "Tender/NIT/Bid reference number (MAX 255 chars)",
            "opening_date": "Bid opening date in YYYY-MM-DD HH:MM:SS format (use 00:00:00 if time not specified)",
            "closing_date": "Bid submission deadline in YYYY-MM-DD HH:MM:SS format",
            "title": "The exact tender title/subject (MAX 500 chars)",
            "source_portal": "Portal name (e.g., GeM, IREPS, CPPP) (MAX 255 chars)",
            "state": "Indian state name (MAX 255 chars)",
            "pincode": "6-digit pincode ONLY",
            "address": "Complete address (MAX 500 chars)",
            "emd_value": "Earnest Money Deposit - numbers only",
            "tender_value": "Estimated contract value - numbers only",
            "minimum_turnover": "Minimum annual turnover - numbers only",
            "profitability_bidder": "Profitability/net worth requirements (MAX 255 chars)",
            "other_financial_criteria": "Other financial eligibility (array)",
            "cash_rich": "Is issuing body cash rich? (true/false)",
            "eligibility": "Eligibility criteria (array)",
            "year_of_experience": "Years of experience required (MAX 255 chars)",
            "past_performance": "Past performance requirements (MAX 500 chars)",
            "oem_collaboration": "OEM authorization required? (true/false)",
            "data_points_oem": "OEM-related details/clause (string)",
            "msme_startup_exemption": "MSME/startup exemptions (true/false)",
            "issuing_body": "Department/organization issuing tender (MAX 500 chars)",
            "description": "Detailed scope of work and objectives (string)",
            "pre_bid_meeting_details": "Pre-bid meeting date, time, location (string)",
            "delivery_timeline": "Project completion timeline (MAX 255 chars)",
            "location_of_delivery": "Project/delivery site location (string)",
            "payment_terms": "Payment schedule and terms (string)",
            "mii_preference": "Make in India preference (true/false)",
            "documents_required": "Required documents (array)",
            "supply": "Supply of goods/material? (true/false)",
            "installation": "Installation/commissioning included? (true/false)",
            "maintainance": "AMC/warranty/support included? (true/false)",
            "service": "Ongoing service/support/training? (true/false)",
        }

        missing_field_list = "\\n".join(
            [
                f"{i+1}. {field}: {field_descriptions.get(field, 'Extract this field')}"
                for i, field in enumerate(missing_fields)
            ]
        )

        prompt = f"""You are doing a RETRY pass to extract ONLY the MISSING fields from an Indian government tender document.

===== DOCUMENT TEXT =====
{text}
===== END DOCUMENT =====

Extract ONLY these {len(missing_fields)} MISSING fields:

{missing_field_list}

CRITICAL RULES:
- Extract ONLY the fields listed above
- Use null if field is truly not present
- For arrays, return JSON arrays
- For boolean fields, return true or false
- Numbers: Extract digits only (remove Rs., INR, commas)

Return ONLY valid JSON with the missing fields:
IMPORTANT:
- Output must start with {{ and end with }}
- Do NOT include any extra text before or after the JSON
"""

        try:
            print(f"  [PHASE 3] Invoking LLM for retry extraction...")
            response = self.llm.invoke(prompt).strip()
            data = self._extract_json_from_response(response)

            if data:
                schema = self._create_empty_schema("llm")
                for field_name in missing_fields:
                    if field_name in data:
                        setattr(
                            schema,
                            field_name,
                            self._build_field(data[field_name], "llm_phase3_retry"),
                        )
                return schema
            else:
                print(f"  [PHASE 3 WARN] Could not extract JSON from LLM response")
                return self._create_empty_schema("llm")
        except Exception as exc:
            print(f"  [PHASE 3 ERROR] Retry extraction failed: {str(exc)[:100]}")
            return self._create_empty_schema("llm")

    def _create_empty_schema(self, source: str) -> ExtractedTenderSchema:
        empty_field = ExtractedField(value=None, confidence=0.0, source=source)
        field_names = [
            "tender_number",
            "title",
            "source_portal",
            "opening_date",
            "closing_date",
            "state",
            "pincode",
            "address",
            "emd_value",
            "tender_value",
            "value_derived_through_emd",
            "eligibility",
            "year_of_experience",
            "past_performance",
            "oem_collaboration",
            "data_points_oem",
            "minimum_turnover",
            "profitability_bidder",
            "other_financial_criteria",
            "cash_rich",
            "pre_bid_meeting_details",
            "delivery_timeline",
            "location_of_delivery",
            "payment_terms",
            "mii_preference",
            "documents_required",
            "supply",
            "installation",
            "maintainance",
            "service",
            "msme_startup_exemption",
            "issuing_body",
            "description",
        ]
        return ExtractedTenderSchema(**{name: empty_field for name in field_names})

    def _build_field(self, value: Any, source: str) -> ExtractedField:
        return ExtractedField(
            value=value,
            confidence=self._assess_confidence(value),
            source=source,
        )

    def _count_filled_fields(self, schema: ExtractedTenderSchema) -> int:
        """Count how many fields have non-null values."""
        count = 0
        for field_name in ExtractedTenderSchema.__annotations__.keys():
            field = getattr(schema, field_name)
            if self._has_value(field.value):
                count += 1
        return count

    def _get_phase1_field_names(self) -> List[str]:
        """Get list of Phase 1 field names (merged: critical identifiers + core fields)."""
        return [
            "tender_number",
            "opening_date",
            "closing_date",
            "title",
            "source_portal",
            "state",
            "pincode",
            "emd_value",
            "tender_value",
            "minimum_turnover",
            "cash_rich",
            "year_of_experience",
            "oem_collaboration",
            "msme_startup_exemption",
            "issuing_body",
            "delivery_timeline",
            "mii_preference",
            "supply",
            "installation",
            "maintainance",
            "service",
        ]

    def _get_phase2_field_names(self) -> List[str]:
        """Get list of Phase 2 field names (was Phase 3 - detailed fields)."""
        return [
            "address",
            "profitability_bidder",
            "other_financial_criteria",
            "eligibility",
            "past_performance",
            "data_points_oem",
            "description",
            "pre_bid_meeting_details",
            "location_of_delivery",
            "payment_terms",
            "documents_required",
        ]

    def _get_phase1_core_field_names(self) -> List[str]:
        """Get list of Phase 1 core fields (18 fields, excluding critical identifiers)."""
        return [
            "title",
            "source_portal",
            "state",
            "pincode",
            "emd_value",
            "tender_value",
            "minimum_turnover",
            "cash_rich",
            "year_of_experience",
            "oem_collaboration",
            "msme_startup_exemption",
            "issuing_body",
            "delivery_timeline",
            "mii_preference",
            "supply",
            "installation",
            "maintainance",
            "service",
        ]

    def _count_phase_filled_fields(
        self, schema: ExtractedTenderSchema, field_names: List[str]
    ) -> int:
        """Count how many fields in a specific phase have non-null values."""
        count = 0
        for field_name in field_names:
            if hasattr(schema, field_name):
                field = getattr(schema, field_name)
                if self._has_value(field.value):
                    count += 1
        return count

    def _merge_phase_results(
        self, target_schema: ExtractedTenderSchema, source_schema: ExtractedTenderSchema
    ):
        """Merge fields from source schema into target schema (only update if target is empty)."""
        for field_name in ExtractedTenderSchema.__annotations__.keys():
            source_field = getattr(source_schema, field_name)
            target_field = getattr(target_schema, field_name)

            if self._has_value(source_field.value) and not self._has_value(
                target_field.value
            ):
                setattr(target_schema, field_name, source_field)

    @staticmethod
    def _has_value(value: Any) -> bool:
        if value is None:
            return False
        if isinstance(value, str) and value.strip().lower() in {"", "null", "n/a"}:
            return False
        return True

    def _apply_fallbacks(
        self, schema: ExtractedTenderSchema, full_text: str
    ) -> ExtractedTenderSchema:
        """Apply regex fallbacks only when field values are actually missing."""
        # Only apply regex if LLM extraction completely failed
        if not self._has_value(schema.tender_number.value):
            tender_number = self._extract_tender_number_regex(full_text)
            if tender_number:
                schema.tender_number = ExtractedField(
                    value=tender_number, confidence=0.7, source="regex"
                )

        if not self._has_value(schema.pincode.value):
            pincode = self._extract_pincode_regex(full_text)
            if pincode:
                schema.pincode = ExtractedField(
                    value=pincode, confidence=0.8, source="regex"
                )

        if not self._has_value(schema.state.value):
            state = self._extract_state_regex(full_text)
            if state:
                schema.state = ExtractedField(
                    value=state, confidence=0.6, source="regex"
                )

        return schema

    def _extract_tender_number_regex(self, text: str) -> Optional[str]:
        patterns = [
            r"Tender\s+(?:ID|Reference|Number)[:\s]+([A-Z0-9/_-]+)",
            r"GEM/\d{4}/[A-Z]/\d+",
            r"\d{4}_[A-Z]+_\d+_\d+",
            r"\b[A-Z]{2,5}[-/]\d{2,6}[-/]\d{1,6}\b",
        ]

        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1) if match.groups() else match.group(0)
        return None

    def _extract_pincode_regex(self, text: str) -> Optional[str]:
        match = re.search(r"\b[1-9]\d{5}\b", text)
        return match.group(0) if match else None

    def _extract_state_regex(self, text: str) -> Optional[str]:
        indian_states = [
            "Andhra Pradesh",
            "Arunachal Pradesh",
            "Assam",
            "Bihar",
            "Chhattisgarh",
            "Goa",
            "Gujarat",
            "Haryana",
            "Himachal Pradesh",
            "Jharkhand",
            "Karnataka",
            "Kerala",
            "Madhya Pradesh",
            "Maharashtra",
            "Manipur",
            "Meghalaya",
            "Mizoram",
            "Nagaland",
            "Odisha",
            "Punjab",
            "Rajasthan",
            "Sikkim",
            "Tamil Nadu",
            "Telangana",
            "Tripura",
            "Uttar Pradesh",
            "Uttarakhand",
            "West Bengal",
            "Delhi",
            "Jammu and Kashmir",
            "Ladakh",
        ]

        text_lower = text.lower()
        for state in indian_states:
            if state.lower() in text_lower:
                return state
        return None

    def _assess_confidence(self, value: Any) -> float:
        if value is None or value == "" or value == "null":
            return 0.0

        if isinstance(value, str):
            lowered = value.lower()
            if lowered in ["n/a", "not found", "unknown", "na", "nil"]:
                return 0.1
            if len(value) < 3:
                return 0.4
            if len(value) > 10:
                return 0.9
            return 0.7

        return 0.9

    def _calculate_confidence(self, schema: ExtractedTenderSchema):
        confidences = []
        for field_name in ["tender_number", "title", "state", "pincode"]:
            field = getattr(schema, field_name)
            confidences.append(field.confidence)

        avg_confidence = sum(confidences) / len(confidences) if confidences else 0.0
        print(f"  Overall extraction confidence: {avg_confidence:.2%}")
