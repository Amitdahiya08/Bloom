from django import forms

from closet.models import Outfit


class OutfitForm(forms.ModelForm):
    class Meta:
        model = Outfit
        fields = ["name", "items"]
        widgets = {"items": forms.CheckboxSelectMultiple}  # tick boxes instead of a list box
