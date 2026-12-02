from django.urls import path
from . import views

urlpatterns = [
    path("", views.index, name="index"),
    path("signup/", views.signup, name="signup"),
    path("thread/new/", views.new_thread, name="new_thread"),
    path("thread/<int:thread_id>/", views.thread, name="thread"),
    path("thread/<int:thread_id>/send/", views.send, name="send"),
    path("thread/<int:thread_id>/upload/", views.upload, name="upload"),
    path("thread/<int:thread_id>/delete/", views.delete_thread, name="delete_thread"),
    path("thread/<int:thread_id>/documents/<int:doc_id>/delete/", views.delete_document, name="delete_document"),
]
