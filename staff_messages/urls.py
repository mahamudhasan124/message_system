from django.urls import path
from . import views

urlpatterns = [
    path('', views.staff_login, name='staff_login'),
    path('verify-otp/', views.verify_otp, name='verify_otp'),
    path('dashboard/', views.staff_dashboard, name='staff_dashboard'),
    path('send-message/', views.send_message, name='send_message'),
    path('edit-message/<int:message_id>/', views.edit_message, name='edit_message'),
    path('delete-message/<int:message_id>/', views.delete_message, name='delete_message'),
    path('message/<int:message_id>/', views.staff_message_detail, name='staff_message_detail'),
    path('mark-all-read/', views.mark_all_as_read, name='mark_all_read'),
    path('mark-read/<int:message_id>/', views.mark_message_as_read, name='mark_message_read'),
    path('director/', views.director_dashboard, name='director_dashboard'),
    path('director/message/<int:message_id>/', views.message_detail, name='message_detail'),
    path('director/create-boss-update/', views.create_boss_update, name='create_boss_update'),
    path('boss/', views.boss_dashboard, name='boss_dashboard'),
    path('quick-share-boss/<int:message_id>/', views.quick_share_with_boss, name='quick_share_with_boss'),
    path('quick-remove-boss/<int:message_id>/', views.quick_remove_from_boss, name='quick_remove_from_boss'),
    path('edit-boss-summary/<int:message_id>/', views.edit_boss_summary, name='edit_boss_summary'),
    path('logout/', views.logout, name='logout'),
]