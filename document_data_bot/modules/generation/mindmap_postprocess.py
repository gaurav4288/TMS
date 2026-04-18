# document_data_bot/modules/generation/mindmap_postprocess.py

import re
from typing import List, Dict, Set, Any

CANONICAL_SECTIONS = {
    "Tender Overview": (["id", "organisation", "amount", "authority"], 1, 10),
    "Bid Deadline/ last date": (["date", "opening", "submission", "time", "venue", "meet"], 1, 12),
    "Scope of Work": (["scope", "delivery", "local content", "address"], 2, 15),
    "Technical Specifications": (["specification", "technical", "power", "accuracy", "range", "warranty"], 1, 20),
    "Eligibility Criteria": (["eligibility", "mse", "turnover", "experience", "exemption", "startup"], 2, 15),
    "Statutory & Compliance Requirements": (["statutory", "compliance", "legal", "ups", "iso", "ce"], 3, 10),
    "Commercial Terms": (["commercial", "cmc", "payment", "billing", "quarterly"], 3, 10),
    "EMD / Bid Security": (["emd", "epbg", "security", "deposit"], 2, 8),
    "Performance Security / PBG": (["pbg", "bank guarantee", "performance"], 3, 8),
    "Documents Required / Annexures": (["document", "annexure", "checklist", "certificate"], 4, 15),
}

class SmartSectionMapper:
    def __init__(self):
        self.junk_keywords = ["not specified", "unknown", "n/a", "____", "tbd", "to be determined"]

    def _clean_fact(self, item: Any) -> Any:
        """Clean up individual facts by removing noise characters and normalizing."""
        if isinstance(item, dict):
            return item  # Keep nested objects as-is
        
        text = str(item)
        # Remove leading/trailing special chars and extra whitespace
        text = re.sub(r'^[/|>\-\s]+|[/|>\-\s]+$', '', text)
        # Replace multiple spaces with single space
        text = re.sub(r'\s+', ' ', text)
        # Remove standalone slashes
        text = re.sub(r'\s+/\s+', ' - ', text)
        return text.strip()

    def _is_junk(self, item: Any) -> bool:
        if isinstance(item, dict): return False # Keep sub-objects
        text = str(item).lower()
        # Remove after cleaning
        cleaned = self._clean_fact(item)
        if len(cleaned) < 5: return True
        return any(junk in text for junk in self.junk_keywords)

    def _similarity(self, s1: Any, s2: Any) -> float:
        # Handle dict comparison (nested objects like {"name": "X", "value": "Y"})
        if isinstance(s1, dict) and isinstance(s2, dict):
            # Compare dict's "name" and "value" fields
            name1 = str(s1.get("name", "")).lower()
            name2 = str(s2.get("name", "")).lower()
            val1 = str(s1.get("value", "")).lower()
            val2 = str(s2.get("value", "")).lower()
            
            # If both name and value match, it's a duplicate
            if name1 == name2 and val1 == val2:
                return 1.0
            
            # Partial similarity on name
            name_set1 = set(re.sub(r'[^a-z0-9 ]', '', name1).split())
            name_set2 = set(re.sub(r'[^a-z0-9 ]', '', name2).split())
            if name_set1 and name_set2:
                return len(name_set1 & name_set2) / len(name_set1 | name_set2)
            return 0.0
        
        # Don't compare dict with non-dict
        if isinstance(s1, dict) or isinstance(s2, dict):
            return 0.0
        
        # String similarity
        set1 = set(re.sub(r'[^a-z0-9 ]', '', str(s1).lower()).split())
        set2 = set(re.sub(r'[^a-z0-9 ]', '', str(s2).lower()).split())
        if not set1 or not set2: return 0.0
        return len(set1 & set2) / len(set1 | set2)

    def _find_best_section(self, node: Dict) -> str:
        content = str(node.get("name", "")).lower()
        for sec, (keywords, _, _) in CANONICAL_SECTIONS.items():
            if any(kw in content for kw in keywords):
                return sec
        return "Tender Overview"

    def map_to_canonical(self, raw_chunks: List[Dict], tender_id: str, title: str) -> List[Dict]:
        sections = {name: {"name": name, "value": []} for name in CANONICAL_SECTIONS.keys()}
        
        for chunk in raw_chunks:
            for node in chunk.get("mindmap", []):
                target = self._find_best_section(node)
                for val in node.get("value", []):
                    # Clean the fact first
                    cleaned_val = self._clean_fact(val)
                    
                    if self._is_junk(cleaned_val): 
                        continue
                    
                    # Deduplication
                    is_duplicate = False
                    for existing in sections[target]["value"]:
                        if self._similarity(cleaned_val, existing) > 0.8:
                            is_duplicate = True
                            break
                    
                    if not is_duplicate:
                        sections[target]["value"].append(cleaned_val)

        # Assemble final hierarchy
        final_list = [f"Tender ID: {tender_id}"]  # Correctly using tender_id
        for name in CANONICAL_SECTIONS.keys():
            if sections[name]["value"]:
                # Limit size per section but keep structure
                sections[name]["value"] = sections[name]["value"][:CANONICAL_SECTIONS[name][2]]
                final_list.append(sections[name])

        return [{"name": title, "value": final_list}]

def build_clean_mindmap(raw_nodes, tender_id, title):
    return SmartSectionMapper().map_to_canonical(raw_nodes, tender_id, title)