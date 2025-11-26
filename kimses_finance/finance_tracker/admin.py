from django.contrib import admin

# Register your models here.
from django.contrib import admin
from .models import Client, Transaction

@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ['name', 'client_id', 'created_at']
    search_fields = ['name']
    readonly_fields = ['client_id', 'created_at']

@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ['client', 'date', 'machine_model', 'amount_charged', 'payment_status']
    list_filter = ['payment_status', 'payment_method', 'date']
    search_fields = ['client__name', 'machine_model']
    readonly_fields = ['transaction_id', 'created_at', 'updated_at']
    date_hierarchy = 'date'