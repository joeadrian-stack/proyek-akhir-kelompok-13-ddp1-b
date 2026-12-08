from django.urls import path

from . import views

app_name = "lost_found"

urlpatterns = [
    path("", views.item_list, name="list"),
    path("saya/", views.my_items, name="mine"),
    path("lapor/", views.item_create, name="create"),
    path("sengketa/<int:dispute_pk>/tanggapi/", views.dispute_respond, name="dispute_respond"),
    path("<int:pk>/", views.item_detail, name="detail"),
    path("<int:pk>/ubah/", views.item_update, name="update"),
    path("<int:pk>/selesai/", views.item_toggle_resolved, name="toggle_resolved"),
    path("<int:pk>/hapus/", views.item_delete, name="delete"),
    path("<int:pk>/serahkan/", views.handover_start, name="handover_start"),
    path("<int:pk>/serahkan/batal/", views.handover_cancel, name="handover_cancel"),
    path("<int:pk>/terima/", views.handover_confirm, name="handover_confirm"),
    path("<int:pk>/sengketa/", views.dispute_create, name="dispute_create"),
]