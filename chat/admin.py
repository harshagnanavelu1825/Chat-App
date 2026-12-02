from django.contrib import admin
from .models import Document, Message, Thread

admin.site.register([Thread, Message, Document])
