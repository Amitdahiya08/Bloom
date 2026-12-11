"""
Muse's API views. Keep them thin: validate the request, call a function in
muse/services.py with a model from muse/providers.py, turn the result into JSON.
"""
from django.conf import settings
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action, api_view
from rest_framework.response import Response

from muse import services
from muse.models import Conversation, Note
from muse.providers import get_chat_model
from muse.serializers import AskSerializer, ChatSerializer, ConversationSerializer, MessageSerializer, NoteSerializer


def error(message: str, code: int = status.HTTP_400_BAD_REQUEST, **extra) -> Response:
    return Response({"error": message, **extra}, status=code)


@api_view(["POST"])
def ask(request):
    data = AskSerializer(data=request.data)
    if not data.is_valid():
        return error("Send a message of 1 to 4000 characters.", details=data.errors)
    answer = services.answer_question(data.validated_data["message"], model=get_chat_model())
    return Response({"reply": answer.reply, "citations": answer.citations, "provider": settings.MUSE_PROVIDER})


class ConversationViewSet(mixins.CreateModelMixin, mixins.RetrieveModelMixin, mixins.ListModelMixin,
                          viewsets.GenericViewSet):
    queryset = Conversation.objects.prefetch_related("messages").order_by("-id")
    serializer_class = ConversationSerializer

    @action(detail=True, methods=["post"])
    def messages(self, request, pk=None):
        conversation = self.get_object()
        data = ChatSerializer(data=request.data)
        if not data.is_valid():
            return error("Send content of 1 to 4000 characters.", details=data.errors)
        reply = services.chat(conversation, data.validated_data["content"], model=get_chat_model())
        return Response(MessageSerializer(reply).data, status=status.HTTP_201_CREATED)


class NoteViewSet(viewsets.ModelViewSet):
    queryset = Note.objects.order_by("-id")
    serializer_class = NoteSerializer
