from django.db import models
import uuid

class Client(models.Model):
    client_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200)
    contact_info = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.name

class Transaction(models.Model):
    PAYMENT_METHODS = [
        ('cash', 'Cash'),
        ('paybill', 'PayBill'),
        ('send_money', 'Send Money'),
        ('bank_transfer', 'Bank Transfer'),
    ]
    
    PAYMENT_STATUS = [
        ('paid', 'Paid'),
        ('unpaid', 'Unpaid'),
        ('partial', 'Partial Payment'),
    ]
    
    transaction_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    client = models.ForeignKey(Client, on_delete=models.CASCADE)
    date = models.DateField()
    machine_model = models.CharField(max_length=200)
    service_description = models.TextField()
    amount_charged = models.DecimalField(max_digits=10, decimal_places=2)
    discount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHODS)
    payment_status = models.CharField(max_length=20, choices=PAYMENT_STATUS)
    amount_paid = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_archived = models.BooleanField(default=False)  # New field for archiving
    archive_period = models.CharField(max_length=50, blank=True, null=True)  # Archive period identifier
    
    def __str__(self):
        return f"{self.client.name} - {self.date} - KES {self.amount_charged}"
    
    @property
    def outstanding_amount(self):
        return self.amount_charged - self.discount - self.amount_paid

class FinancialPeriod(models.Model):
    """Model to track financial periods/archives"""
    period_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100)
    start_date = models.DateField()
    end_date = models.DateField()
    total_transactions = models.IntegerField(default=0)
    total_charged = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    total_paid = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    total_outstanding = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=False)
    notes = models.TextField(blank=True)
    
    def __str__(self):
        return f"{self.name} ({self.start_date} to {self.end_date})"
    
    @property
    def completion_percentage(self):
        if self.total_charged > 0:
            return (self.total_paid / self.total_charged) * 100
        return 0