from django import forms
from django.forms.fields import JSONField

from .models import (
    tender_management_system_config,
    internal_services_config,
    account_config,
)


class BaseConfigForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):
        edit_access = kwargs.pop("edit_access", False)
        super().__init__(*args, **kwargs)

        for field in self.fields.values():
            if isinstance(field, JSONField):
                field.widget.attrs["class"] = "json-field"

            if not edit_access:
                field.widget.attrs["readonly"] = True
                field.widget.attrs["disabled"] = True


class TenderManagementSystemConfigForm(BaseConfigForm):
    class Meta:
        model = tender_management_system_config
        fields = "__all__"
        exclude = ["last_modified_by", "last_modified_on", "version_name"]


class AccountConfigUpdateForm(BaseConfigForm):
    class Meta:
        model = account_config
        fields = "__all__"
        exclude = ["last_modified_by", "last_modified_on", "version_name"]


class InternalServicesConfigUpdateForm(BaseConfigForm):
    class Meta:
        model = internal_services_config
        fields = "__all__"
        exclude = ["last_modified_by", "last_modified_on", "version_name"]


from django.forms import modelformset_factory

TenderManagementSystemConfigFormSet = modelformset_factory(
    tender_management_system_config,
    form=TenderManagementSystemConfigForm,
    extra=11,  # 👈 always show 11 forms
    can_delete=False,
)
