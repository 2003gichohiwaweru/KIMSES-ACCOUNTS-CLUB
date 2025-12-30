from django import forms
from .models import Transaction, Client, FinancialPeriod

class ClientForm(forms.ModelForm):
    class Meta:
        model = Client
        fields = ['name', 'contact_info']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter client name'
            }),
            'contact_info': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Contact information',
                'rows': 3
            }),
        }

class TransactionForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # If no clients exist, add a message
        if not Client.objects.exists():
            self.fields['client'].help_text = 'No clients available. Please add a client first.'
    
    class Meta:
        model = Transaction
        fields = ['client', 'date', 'machine_model', 'service_description', 
                 'amount_charged', 'discount', 'payment_method', 
                 'payment_status', 'amount_paid']
        widgets = {
            'client': forms.Select(attrs={'class': 'form-control'}),
            'date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'machine_model': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g., HP LaserJet Pro, Dell Optiplex'
            }),
            'service_description': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Describe the repair/service performed',
                'rows': 3
            }),
            'amount_charged': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': '15000'
            }),
            'discount': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': '0'
            }),
            'payment_method': forms.Select(attrs={'class': 'form-control'}),
            'payment_status': forms.Select(attrs={'class': 'form-control'}),
            'amount_paid': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': '14000'
            }),
        }

class FinancialPeriodForm(forms.ModelForm):
    class Meta:
        model = FinancialPeriod
        fields = ['name', 'start_date', 'end_date', 'notes']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g., January 2025, Q1 2025'
            }),
            'start_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'end_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Notes about this financial period',
                'rows': 3
            }),
        }