from django.contrib.auth.models import User
from rest_framework import serializers

from pins.models import Board, Pin


class PinSerializer(serializers.ModelSerializer):
    class Meta:
        model = Pin
        fields = ["id", "title", "image_url", "note", "created_at"]


class BoardSerializer(serializers.ModelSerializer):
    owner = serializers.ReadOnlyField(source="owner.username")  # shown, never accepted from the client
    pins = PinSerializer(many=True, read_only=True)

    class Meta:
        model = Board
        fields = ["id", "name", "is_public", "owner", "pins", "created_at"]


class ShareSerializer(serializers.Serializer):
    """The body of a share request: {"to": "<username>"}. Unknown usernames are a 400."""

    to = serializers.SlugRelatedField(slug_field="username", queryset=User.objects.all())
