from django.urls import path

from chatbot.api.views import ChatbotView

urlpatterns = [
    path('chatbot/', ChatbotView.as_view(), name='chatbot'),
]
