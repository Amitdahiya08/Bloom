from rest_framework import serializers

from spotlight.models import Creator, Post


class PostSerializer(serializers.ModelSerializer):
    creator = serializers.SlugRelatedField(slug_field="handle", queryset=Creator.objects.all())

    class Meta:
        model = Post
        fields = ["id", "creator", "title", "created_at"]
        read_only_fields = ["created_at"]


class EventSerializer(serializers.Serializer):
    kind = serializers.ChoiceField(choices=["view", "like"])
