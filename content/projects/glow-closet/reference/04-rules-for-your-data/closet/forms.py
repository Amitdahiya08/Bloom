from django import forms

from closet.models import Outfit

MIN_OUTFIT_ITEMS = 2


class OutfitForm(forms.ModelForm):
    class Meta:
        model = Outfit
        fields = ["name", "items"]
        widgets = {"items": forms.CheckboxSelectMultiple}  # tick boxes instead of a list box

    def clean_items(self):
        """Runs after Django's own checks on "items": our closet's rules for an outfit."""
        items = self.cleaned_data["items"]
        if len(items) < MIN_OUTFIT_ITEMS:
            raise forms.ValidationError("An outfit needs at least two items.")
        dirty = [item.name for item in items if item.in_laundry]
        if dirty:
            raise forms.ValidationError(f"{', '.join(dirty)} is in the laundry. Pick something clean.")
        return items
