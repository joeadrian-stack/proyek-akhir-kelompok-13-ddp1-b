from django.urls import path
from . import views

app_name = "notifications"

urlpatterns = [
    path("", views.reminder_list, name="list"),
    path("buat/", views.reminder_create, name="create"),
    path("buat-teks-ai/", views.generate_reminder_text, name="generate_text"),
    path("<int:pk>/ubah/", views.reminder_update, name="update"),
    path("<int:pk>/batal/", views.reminder_cancel, name="cancel"),
    path("<int:pk>/coba-lagi/", views.reminder_retry, name="retry"),
]
