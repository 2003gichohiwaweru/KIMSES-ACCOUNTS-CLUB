from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('add-transaction/', views.add_transaction, name='add_transaction'),
    path('edit-transaction/<uuid:transaction_id>/', views.edit_transaction, name='edit_transaction'),
    path('add-client/', views.add_client, name='add_client'),
    path('export-excel/', views.export_to_excel, name='export_excel'),
    path('download-excel/', views.download_excel, name='download_excel'),
    path('download-client-excel/<uuid:client_id>/', views.download_client_excel, name='download_client_excel'),
    path('delete-transaction/<uuid:transaction_id>/', views.delete_transaction, name='delete_transaction'),
    path('client/<uuid:client_id>/', views.client_detail, name='client_detail'),
    path('api/clients/', views.get_clients_json, name='get_clients_json'),
    
    # New archive/period management URLs
    path('start-new-period/', views.start_new_period, name='start_new_period'),
    path('archived-transactions/', views.view_archived_transactions, name='view_archived_transactions'),
    path('archived-transactions/<uuid:period_id>/', views.view_archived_transactions, name='view_archived_period'),
    path('restore-archive/<uuid:period_id>/', views.restore_from_archive, name='restore_from_archive'),
    path('delete-period/<uuid:period_id>/', views.delete_period, name='delete_period'),
    path('financial-summary/', views.financial_summary, name='financial_summary'),
    path('export-archive-excel/<uuid:period_id>/', views.export_archive_to_excel, name='export_archive_excel'),
]