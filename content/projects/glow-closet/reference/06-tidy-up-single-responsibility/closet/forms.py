from django import forms

from closet.models import Outfit
from closet.services import outfit_problems


class OutfitForm(forms.ModelForm):
    class Meta:
        model = Outfit
        fields = ["name", "items"]
        widgets = {"items": forms.CheckboxSelectMultiple}  # tick boxes instead of a list box

    def clean_items(self):
        """The form only translates the closet's rules (in services.py) into form errors."""
        items = self.cleaned_data["items"]
        problems = outfit_problems(items)
        if problems:
            raise forms.ValidationError(problems)
        return items
