"""
Muse's API views. Keep them thin: validate the request, call a function in
muse/services.py with a model from muse/providers.py, turn the result into JSON.
"""
from django.conf import settings
from rest_framework import serializers, status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from muse import services
from muse.providers import get_chat_model


class AskSerializer(serializers.Serializer):
    message = serializers.CharField(max_length=4000)


def error(message: str, code: int = status.HTTP_400_BAD_REQUEST, **extra) -> Response:
    return Response({"error": message, **extra}, status=code)


@api_view(["POST"])
def ask(request):
    data = AskSerializer(data=request.data)
    if not data.is_valid():
        return error("Send a message of 1 to 4000 characters.", details=data.errors)
    reply = services.ask(data.validated_data["message"], model=get_chat_model())
    return Response({"reply": reply, "provider": settings.MUSE_PROVIDER})
