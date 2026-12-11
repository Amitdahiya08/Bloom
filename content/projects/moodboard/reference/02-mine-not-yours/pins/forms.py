from django import forms

from pins.models import Board, Pin


class BoardForm(forms.ModelForm):
    class Meta:
        model = Board
        fields = ["name", "is_public"]  # never "owner": the owner is whoever is logged in


class PinForm(forms.ModelForm):
    class Meta:
        model = Pin
        fields = ["title", "image_url", "note"]  # never "board": it comes from the URL
