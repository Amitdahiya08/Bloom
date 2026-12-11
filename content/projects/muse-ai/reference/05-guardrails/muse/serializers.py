from rest_framework import serializers

from muse.models import Conversation, Message, Note


class AskSerializer(serializers.Serializer):
    message = serializers.CharField(max_length=4000)


class PlanRequestSerializer(serializers.Serializer):
    goal = serializers.CharField(max_length=500)


class ChatSerializer(serializers.Serializer):
    content = serializers.CharField(max_length=4000)


class MessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Message
        fields = ["id", "role", "content", "steps", "created_at"]


class ConversationSerializer(serializers.ModelSerializer):
    messages = MessageSerializer(many=True, read_only=True)

    class Meta:
        model = Conversation
        fields = ["id", "title", "created_at", "messages"]


class NoteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Note
        fields = ["id", "title", "body", "created_at"]
