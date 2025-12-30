from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse, HttpResponse
from django.contrib import messages
from django.db.models import Sum, Count, Q
from django.utils import timezone
import os
from datetime import datetime
from .models import Transaction, Client, FinancialPeriod
from .forms import TransactionForm, ClientForm, FinancialPeriodForm
from .utils.excel_handler import ExcelHandler

def dashboard(request):
    """Main dashboard view - shows only active (non-archived) transactions"""
    # Get active period or create default
    active_period = FinancialPeriod.objects.filter(is_active=True).first()
    if not active_period:
        active_period = FinancialPeriod.objects.create(
            name="Default Period",
            start_date=timezone.now().date(),
            end_date=timezone.now().date() + timezone.timedelta(days=365),
            is_active=True
        )
    
    # Only show non-archived transactions
    transactions = Transaction.objects.filter(is_archived=False).order_by('date')
    clients = Client.objects.all()
    
    # Calculate totals - handle None values
    total_records = transactions.count()
    total_received = transactions.aggregate(Sum('amount_paid'))['amount_paid__sum'] or 0
    total_charged = transactions.aggregate(Sum('amount_charged'))['amount_charged__sum'] or 0
    total_discount = transactions.aggregate(Sum('discount'))['discount__sum'] or 0
    total_outstanding = total_charged - total_discount - total_received
    
    # Get all financial periods for dropdown
    financial_periods = FinancialPeriod.objects.all().order_by('-created_at')
    
    # Excel file info
    excel_handler = ExcelHandler()
    file_info = excel_handler.get_file_info()
    
    context = {
        'transactions': transactions,
        'clients': clients,
        'total_records': total_records,
        'total_received': total_received,
        'total_outstanding': total_outstanding,
        'file_info': file_info,
        'financial_periods': financial_periods,
        'active_period': active_period,
    }
    
    return render(request, 'finance_tracker/dashboard.html', context)

def add_transaction(request):
    """Handle transaction creation"""
    if request.method == 'POST':
        form = TransactionForm(request.POST)
        if form.is_valid():
            transaction = form.save()
            messages.success(request, 'Transaction added successfully!')
            return redirect('dashboard')
    else:
        form = TransactionForm()
    
    return render(request, 'finance_tracker/add_transaction.html', {'form': form})

def edit_transaction(request, transaction_id):
    """Handle transaction editing"""
    transaction = get_object_or_404(Transaction, transaction_id=transaction_id)
    
    if request.method == 'POST':
        form = TransactionForm(request.POST, instance=transaction)
        if form.is_valid():
            form.save()
            messages.success(request, 'Transaction updated successfully!')
            return redirect('dashboard')
    else:
        form = TransactionForm(instance=transaction)
    
    context = {
        'form': form,
        'transaction': transaction,
        'is_edit': True,
    }
    return render(request, 'finance_tracker/add_transaction.html', context)

def add_client(request):
    """Handle client creation via AJAX"""
    if request.method == 'POST':
        form = ClientForm(request.POST)
        if form.is_valid():
            client = form.save()
            return JsonResponse({
                'success': True,
                'client_id': client.client_id,
                'client_name': client.name
            })
        else:
            return JsonResponse({'success': False, 'errors': form.errors})
    
    return JsonResponse({'success': False, 'error': 'Invalid request'})

def export_to_excel(request):
    """Export all data to Excel and offer download"""
    try:
        print("=== Starting Excel Export ===")
        
        # Get transactions
        transactions = Transaction.objects.all().select_related('client')
        print(f"Found {transactions.count()} transactions")
        
        excel_handler = ExcelHandler()
        
        # Create the Excel file
        print("Creating Excel file...")
        success = excel_handler.create_excel_file(transactions)
        
        if success:
            # Check if file was created successfully
            file_info = excel_handler.get_file_info()
            if file_info['exists']:
                print(f"Excel file created successfully: {file_info['filename']}")
                messages.success(request, 'Data exported to Excel successfully! File is ready for download.')
            else:
                print("Excel file was not created")
                messages.error(request, 'Excel file was not created successfully.')
        else:
            print("Excel file creation failed")
            messages.error(request, 'Failed to create Excel file. Please check the server logs.')
            
    except Exception as e:
        error_msg = f'Error exporting to Excel: {str(e)}'
        print(error_msg)
        import traceback
        print(f"Full error: {traceback.format_exc()}")
        messages.error(request, error_msg)
    
    return redirect('dashboard')

def download_excel(request):
    """Download the Excel file"""
    try:
        excel_handler = ExcelHandler()
        file_info = excel_handler.get_file_info()
        
        if file_info['exists']:
            # Read the file and create response
            with open(excel_handler.file_path, 'rb') as excel_file:
                response = HttpResponse(
                    excel_file.read(),
                    content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                )
                response['Content-Disposition'] = f'attachment; filename="{excel_handler.filename}"'
                return response
        else:
            messages.error(request, 'No Excel file found. Please export data first.')
            
    except Exception as e:
        messages.error(request, f'Error downloading Excel file: {str(e)}')
    
    return redirect('dashboard')

def download_client_excel(request, client_id):
    """Download Excel file for specific client"""
    try:
        client = get_object_or_404(Client, client_id=client_id)
        transactions = Transaction.objects.filter(client=client).select_related('client')
        
        if transactions.exists():
            # Create a custom filename for the client
            filename = f"Kimses_Client_{client.name.replace(' ', '_')}_{client_id[:8]}.xlsx"
            excel_handler = ExcelHandler(filename=filename)
            
            # Create Excel file with only this client's transactions
            success = excel_handler.create_client_excel_file(client, transactions)
            
            if success:
                file_info = excel_handler.get_file_info()
                if file_info['exists']:
                    # Read the file and create response
                    with open(excel_handler.file_path, 'rb') as excel_file:
                        response = HttpResponse(
                            excel_file.read(),
                            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                        )
                        response['Content-Disposition'] = f'attachment; filename="{filename}"'
                        return response
                else:
                    messages.error(request, 'Client Excel file was not created successfully.')
            else:
                messages.error(request, 'Failed to create client Excel file.')
        else:
            messages.error(request, f'No transactions found for client: {client.name}')
            
    except Exception as e:
        messages.error(request, f'Error downloading client Excel file: {str(e)}')
        import traceback
        print(f"Client Excel download error: {traceback.format_exc()}")
    
    return redirect('client_detail', client_id=client_id)

def delete_transaction(request, transaction_id):
    """Delete a transaction"""
    transaction = get_object_or_404(Transaction, transaction_id=transaction_id)
    if request.method == 'POST':
        transaction.delete()
        messages.success(request, 'Transaction deleted successfully!')
        return redirect('dashboard')
    
    return JsonResponse({'success': True})

def client_detail(request, client_id):
    """View client details"""
    client = get_object_or_404(Client, client_id=client_id)
    transactions = Transaction.objects.filter(client=client).order_by('-date')
    
    # Client statistics
    client_stats = transactions.aggregate(
        total_transactions=Count('transaction_id'),
        total_charged=Sum('amount_charged'),
        total_paid=Sum('amount_paid'),
        total_discount=Sum('discount')
    )
    
    outstanding = (client_stats['total_charged'] or 0) - (client_stats['total_discount'] or 0) - (client_stats['total_paid'] or 0)
    
    context = {
        'client': client,
        'transactions': transactions,
        'client_stats': client_stats,
        'outstanding': outstanding,
    }
    
    return render(request, 'finance_tracker/client_detail.html', context)

def get_clients_json(request):
    """Return clients as JSON for dropdown"""
    clients = Client.objects.all().values('client_id', 'name')
    return JsonResponse(list(clients), safe=False)

def start_new_period(request):
    """Start a new financial period by archiving current records"""
    if request.method == 'POST':
        form = FinancialPeriodForm(request.POST)
        if form.is_valid():
            # Deactivate all other periods
            FinancialPeriod.objects.update(is_active=False)
            
            # Create new period
            new_period = form.save(commit=False)
            new_period.is_active = True
            new_period.save()
            
            # Archive all current transactions
            active_transactions = Transaction.objects.filter(is_archived=False)
            
            # Calculate period totals
            total_transactions = active_transactions.count()
            total_charged = active_transactions.aggregate(Sum('amount_charged'))['amount_charged__sum'] or 0
            total_paid = active_transactions.aggregate(Sum('amount_paid'))['amount_paid__sum'] or 0
            total_discount = active_transactions.aggregate(Sum('discount'))['discount__sum'] or 0
            total_outstanding = total_charged - total_discount - total_paid
            
            # Update period with totals
            new_period.total_transactions = total_transactions
            new_period.total_charged = total_charged
            new_period.total_paid = total_paid
            new_period.total_outstanding = total_outstanding
            new_period.save()
            
            # Archive transactions
            active_transactions.update(
                is_archived=True,
                archive_period=new_period.name
            )
            
            messages.success(
                request, 
                f'New financial period "{new_period.name}" started successfully! '
                f'{total_transactions} transactions archived.'
            )
            return redirect('dashboard')
    else:
        form = FinancialPeriodForm(initial={
            'name': f"Period {datetime.now().strftime('%Y-%m')}",
            'start_date': timezone.now().date(),
            'end_date': timezone.now().date() + timezone.timedelta(days=30)
        })
    
    return render(request, 'finance_tracker/start_new_period.html', {'form': form})

def view_archived_transactions(request, period_id=None):
    """View archived transactions for a specific period"""
    if period_id:
        period = get_object_or_404(FinancialPeriod, period_id=period_id)
        transactions = Transaction.objects.filter(
            is_archived=True, 
            archive_period=period.name
        ).order_by('date')
        periods = FinancialPeriod.objects.filter(pk=period.pk)
    else:
        period = None
        transactions = Transaction.objects.filter(is_archived=True).order_by('date')
        periods = FinancialPeriod.objects.all().order_by('-created_at')
    
    # Calculate totals for archived transactions
    total_records = transactions.count()
    total_received = transactions.aggregate(Sum('amount_paid'))['amount_paid__sum'] or 0
    total_charged = transactions.aggregate(Sum('amount_charged'))['amount_charged__sum'] or 0
    total_discount = transactions.aggregate(Sum('discount'))['discount__sum'] or 0
    total_outstanding = total_charged - total_discount - total_received
    
    context = {
        'transactions': transactions,
        'period': period,
        'periods': periods,
        'total_records': total_records,
        'total_received': total_received,
        'total_charged': total_charged,
        'total_discount': total_discount,
        'total_outstanding': total_outstanding,
        'is_archive_view': True,
    }
    
    return render(request, 'finance_tracker/archive_view.html', context)

def restore_from_archive(request, period_id):
    """Restore transactions from a specific archive period"""
    period = get_object_or_404(FinancialPeriod, period_id=period_id)
    
    if request.method == 'POST':
        # Restore transactions from this period
        transactions_to_restore = Transaction.objects.filter(
            archive_period=period.name,
            is_archived=True
        )
        
        restored_count = transactions_to_restore.update(is_archived=False)
        
        messages.success(
            request, 
            f'{restored_count} transactions restored from "{period.name}"'
        )
        return redirect('dashboard')
    
    context = {
        'period': period,
        'transaction_count': Transaction.objects.filter(
            archive_period=period.name,
            is_archived=True
        ).count()
    }
    return render(request, 'finance_tracker/confirm_restore.html', context)

def delete_period(request, period_id):
    """Delete a financial period and its archived transactions"""
    period = get_object_or_404(FinancialPeriod, period_id=period_id)
    
    if request.method == 'POST':
        # Delete transactions from this period
        Transaction.objects.filter(archive_period=period.name).delete()
        
        # Delete the period
        period_name = period.name
        period.delete()
        
        messages.success(request, f'Period "{period_name}" and all its transactions deleted successfully!')
        return redirect('dashboard')
    
    context = {
        'period': period,
        'transaction_count': Transaction.objects.filter(archive_period=period.name).count()
    }
    return render(request, 'finance_tracker/confirm_delete_period.html', context)

def financial_summary(request):
    """View overall financial summary across all periods"""
    # Get all periods
    periods = FinancialPeriod.objects.all().order_by('-created_at')
    
    # Calculate overall totals
    all_transactions = Transaction.objects.all()
    overall_totals = {
        'total_transactions': all_transactions.count(),
        'total_charged': all_transactions.aggregate(Sum('amount_charged'))['amount_charged__sum'] or 0,
        'total_paid': all_transactions.aggregate(Sum('amount_paid'))['amount_paid__sum'] or 0,
        'total_discount': all_transactions.aggregate(Sum('discount'))['discount__sum'] or 0,
    }
    overall_totals['total_outstanding'] = (
        overall_totals['total_charged'] - 
        overall_totals['total_discount'] - 
        overall_totals['total_paid']
    )
    
    # Calculate active (non-archived) totals
    active_transactions = Transaction.objects.filter(is_archived=False)
    active_totals = {
        'total_transactions': active_transactions.count(),
        'total_charged': active_transactions.aggregate(Sum('amount_charged'))['amount_charged__sum'] or 0,
        'total_paid': active_transactions.aggregate(Sum('amount_paid'))['amount_paid__sum'] or 0,
        'total_discount': active_transactions.aggregate(Sum('discount'))['discount__sum'] or 0,
    }
    active_totals['total_outstanding'] = (
        active_totals['total_charged'] - 
        active_totals['total_discount'] - 
        active_totals['total_paid']
    )
    
    context = {
        'periods': periods,
        'overall_totals': overall_totals,
        'active_totals': active_totals,
    }
    
    return render(request, 'finance_tracker/financial_summary.html', context)

def export_archive_to_excel(request, period_id):
    """Export archived transactions for a specific period to Excel"""
    try:
        period = get_object_or_404(FinancialPeriod, period_id=period_id)
        transactions = Transaction.objects.filter(
            is_archived=True,
            archive_period=period.name
        ).select_related('client')
        
        filename = f"Kimses_Archive_{period.name.replace(' ', '_')}.xlsx"
        excel_handler = ExcelHandler(filename=filename)
        
        # Create the Excel file
        success = excel_handler.create_excel_file(transactions)
        
        if success:
            file_info = excel_handler.get_file_info()
            if file_info['exists']:
                # Read the file and create response
                with open(excel_handler.file_path, 'rb') as excel_file:
                    response = HttpResponse(
                        excel_file.read(),
                        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                    )
                    response['Content-Disposition'] = f'attachment; filename="{filename}"'
                    return response
            else:
                messages.error(request, 'Archive Excel file was not created successfully.')
        else:
            messages.error(request, 'Failed to create archive Excel file.')
            
    except Exception as e:
        messages.error(request, f'Error exporting archive to Excel: {str(e)}')
    
    return redirect('view_archived_transactions', period_id=period_id)