from rest_framework import serializers

from chatbot.services import MAX_MESSAGE_CHARS


class ChatHistoryItemSerializer(serializers.Serializer):
    role = serializers.ChoiceField(choices=['user', 'assistant'])
    content = serializers.CharField(max_length=2000, trim_whitespace=True)


class ChatbotRequestSerializer(serializers.Serializer):
    message = serializers.CharField(
        max_length=MAX_MESSAGE_CHARS,
        trim_whitespace=True,
        allow_blank=False,
    )
    history = ChatHistoryItemSerializer(many=True, required=False, default=list)

    def validate_history(self, value):
        if len(value) > 10:
            raise serializers.ValidationError("Conversation history is limited to 10 messages.")
        return value
