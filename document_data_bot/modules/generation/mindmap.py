import json
import re
from typing import List, Dict
from langchain_ollama import OllamaLLM  # Or your specific LLM wrapper
from document_data_bot.modules.processing.text_preprocessing import (
    preprocess_tender_text,
)
from document_data_bot.modules.generation.mindmap_postprocess import (
    build_clean_mindmap,
)


class MindMapJSONGenerator:
    def __init__(self, model: str = None, temperature: float = 0.1):
        from document_data_bot import constants as _const

        model = model or _const.OLLAMA_MODEL_NAME
        self.llm = OllamaLLM(
            model=model,
            temperature=temperature,
            format="json",
        )

    def _get_extraction_prompt(self, text_chunk: str, doc_name: str = "main") -> str:
        return f"""You are an expert government tender analyst and information architect specializing in procurement document analysis.

    Your task is to analyze the tender document section and generate a deeply structured, hierarchical mindmap in JSON format. Think like NotebookLM - create meaningful semantic clusters with 3-4 levels of depth.

    EXTRACTION PRINCIPLES:
    1. IDENTIFY CORE PILLARS: Extract 4-8 major domains (Technical, Financial, Legal, Administrative, etc.)
    2. DRILL DOWN: Each pillar should have 2-4 sub-categories, and each sub-category 2-5 specific facts/requirements
    3. BE SPECIFIC: Include concrete numbers, dates, percentages, and named entities
    4. PRESERVE CONTEXT: Maintain relationships between parent and child concepts
    5. USE CONSISTENT LABELING: Section names should be noun phrases (3-5 words), facts should be complete sentences

    JSON SCHEMA (Strict):
    {{
    "mindmap": [
        {{
        "name": "PILLAR_NAME",
        "type": "category",
        "description": "Brief context of this pillar",
        "value": [
            {{
            "name": "SUB_CATEGORY",
            "type": "group",
            "value": [
                "Specific fact or requirement with exact details",
                "Another concrete detail",
                {{
                "name": "DEEPER_GROUPING",
                "type": "cluster",
                "value": [
                    "Granular detail 1",
                    "Granular detail 2"
                ]
                }}
            ]
            }},
            "Direct fact under pillar (when no sub-grouping needed)"
        ]
        }}
    ],
    }}

    TENDER DOCUMENT SECTION [{doc_name}]:

    {text_chunk}

    INSTRUCTIONS:
    - Create MAXIMUM 3-4 levels of nesting for complex topics
    - Use "type" field: "category" (level 1), "group" (level 2), "cluster" (level 3), "leaf" (implied for strings)
    - If text is sparse, flatten structure (fewer levels)
    - If text is dense, maximize hierarchical depth
    - Ensure sibling nodes at same level are mutually exclusive and collectively exhaustive
    - Include specific figures, dates, and named entities in leaf nodes

    Return ONLY valid JSON matching the schema above."""

    def _extract_json_payload(self, response: str) -> Dict:
        """Best-effort JSON extraction from model response."""
        if not response:
            return {}

        try:
            payload = json.loads(response)
            if isinstance(payload, dict):
                return payload
        except Exception:
            pass

        fenced = re.search(r"```(?:json)?\s*(\{[\s\S]*?\})\s*```", response)
        if fenced:
            try:
                payload = json.loads(fenced.group(1))
                if isinstance(payload, dict):
                    return payload
            except Exception:
                pass

        braces = re.search(r"\{[\s\S]*\}", response)
        if braces:
            try:
                payload = json.loads(braces.group(0))
                if isinstance(payload, dict):
                    return payload
            except Exception:
                pass

        return {}

    def generate(self, raw_text: str, tender_id: str, title: str) -> List[Dict]:
        """Generates mindmap extractions per document section without chunk iteration."""

        # Split raw_text into document sections (--main--, --doc1--, etc.)
        from document_data_bot import constants as _const

        doc_sections = self._split_by_document(
            raw_text, pattern=_const.DOC_SECTION_PATTERN
        )
        raw_extractions = []

        for doc_name, doc_text in doc_sections:
            print(f"\n[MindMap] Processing document: {doc_name}")

            cleaned_text = preprocess_tender_text(doc_text)
            doc_len = len(cleaned_text)
            token_est = int(doc_len / 4)
            print(
                f"[LLM] 🧠 {doc_name} full document extraction... (chars: {doc_len}, est tokens: {token_est})"
            )

            try:
                prompt = self._get_extraction_prompt(cleaned_text, doc_name)
                response = self.llm.invoke(prompt)
                data = self._extract_json_payload(response)
                if isinstance(data.get("mindmap"), list) and data.get("mindmap"):
                    for node in data.get("mindmap", []):
                        node["_source_doc"] = doc_name
                    raw_extractions.append(data)
                else:
                    print(
                        f"[MindMap] ⚠ No valid mindmap nodes extracted for {doc_name}."
                    )
            except Exception as e:
                print(f"[MindMap] ⚠ Error in {doc_name} extraction: {e}")
                continue

        print(
            f"[MindMap] 🔄 Synthesizing final result from {len(raw_extractions)} extractions..."
        )
        return build_clean_mindmap(
            raw_nodes=raw_extractions,
            tender_id=tender_id,
            title=title,
        )

    def _split_by_document(self, text: str, pattern: str) -> List[tuple]:
        """Split text into document sections by provided pattern (e.g., --main--, --doc1--, etc.)"""
        import re

        parts = re.split(pattern, text)

        doc_sections = []
        for i in range(1, len(parts), 2):
            if i < len(parts):
                doc_name = parts[i].strip("-")
                doc_text = parts[i + 1] if i + 1 < len(parts) else ""
                if doc_text.strip():
                    doc_sections.append((doc_name, doc_text))

        # If no sections found, treat entire text as main
        if not doc_sections:
            doc_sections = [("main", text)]

        return doc_sections
