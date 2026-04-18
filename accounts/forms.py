# from django import forms


# class BulkUserUploadForm(forms.Form):
#     file = forms.FileField(
#         required=False,
#         help_text="Upload CSV / Excel / JSON file",
#     )

#     raw_json = forms.CharField(
#         required=False,
#         widget=forms.Textarea(
#             attrs={
#                 "rows": 10,
#                 "placeholder": "Paste JSON here...\n\n"
#                 '[{"email": "user@example.com", "first_name": "User"}]',
#                 "style": "width:100%; font-family: monospace;",
#             }
#         ),
#         help_text="OR paste JSON directly",
#     )

#     def clean(self):
#         cleaned = super().clean()

#         if not cleaned.get("file") and not cleaned.get("raw_json"):
#             raise forms.ValidationError("Please upload a file or paste JSON data.")

#         return cleaned


import json
from django import forms


class BulkUserUploadForm(forms.Form):
    file = forms.FileField(required=False)
    json_text = forms.CharField(
        required=False,
        widget=forms.Textarea(
            attrs={
                "rows": 10,
                "style": "width:100%; font-family: monospace;",
                "placeholder": (
                    "Paste VALID JSON only\n\n"
                    "[\n"
                    "  {\n"
                    '    "email": "user@company.com",\n'
                    '    "username": "user",\n'
                    '    "first_name": "User",\n'
                    '    "last_name": "Name"\n'
                    "  }\n"
                    "]"
                ),
            }
        ),
        label="Paste JSON (optional)",
    )

    def clean(self):
        cleaned_data = super().clean()
        file = cleaned_data.get("file")
        json_text = cleaned_data.get("json_text")

        if not file and not json_text:
            raise forms.ValidationError("Please upload a file OR paste JSON data.")

        if file and json_text:
            raise forms.ValidationError(
                "Please use only ONE method: file OR JSON, not both."
            )

        # 🔥 JSON VALIDATION (FIELD-LEVEL ERROR)
        if json_text:
            try:
                parsed = json.loads(json_text)

                if not isinstance(parsed, list):
                    self.add_error("json_text", "JSON must be a list of objects.")

                for idx, row in enumerate(parsed, start=1):
                    if not isinstance(row, dict):
                        self.add_error(
                            "json_text", f"Item #{idx} is not a valid object."
                        )
                    if "email" not in row:
                        self.add_error(
                            "json_text", f"Item #{idx} missing required field: email"
                        )

            except json.JSONDecodeError as e:
                self.add_error(
                    "json_text",
                    "Invalid JSON format. "
                    "Common causes:\n"
                    "• Trailing commas\n"
                    "• Missing quotes\n"
                    "• Invalid brackets\n\n"
                    f"Details: {e}",
                )

        return cleaned_data
