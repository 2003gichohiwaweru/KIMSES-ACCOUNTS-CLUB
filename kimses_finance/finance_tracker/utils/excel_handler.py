import pandas as pd
from datetime import datetime, timedelta
import os
from django.conf import settings

class ExcelHandler:
    def __init__(self, filename="Kimses_Systems_Financial_Tracker.xlsx"):
        self.filename = filename
        self.file_path = os.path.join(settings.BASE_DIR, filename)
        
    def create_excel_file(self, transactions):
        """Create Excel file using pandas only"""
        try:
            print(f"Starting Excel export for {len(transactions)} transactions...")
            
            # Create Excel writer
            with pd.ExcelWriter(self.file_path, engine='openpyxl') as writer:
                if transactions:
                    print("Creating sheets with transaction data...")
                    self._create_main_sheet(writer, transactions)
                    self._create_weekly_summary(writer, transactions)
                    self._create_outstanding_sheet(writer, transactions)
                    self._create_client_summary(writer, transactions)
                else:
                    print("No transactions found, creating empty sheet...")
                    # Create empty data frame for no data
                    empty_df = pd.DataFrame({
                        'Message': ['No transaction data available', 
                                   'Please add transactions through the web interface']
                    })
                    empty_df.to_excel(writer, sheet_name='No Data', index=False)
            
            print(f"Excel file created successfully at: {self.file_path}")
            return True
            
        except Exception as e:
            print(f"ERROR creating Excel file: {str(e)}")
            import traceback
            print(f"Full traceback: {traceback.format_exc()}")
            return False
    
    def create_client_excel_file(self, client, transactions):
        """Create Excel file for specific client"""
        try:
            print(f"Starting Excel export for client: {client.name}")
            
            # Create Excel writer
            with pd.ExcelWriter(self.file_path, engine='openpyxl') as writer:
                if transactions:
                    print("Creating client-specific sheets...")
                    
                    # Client Transaction History Sheet
                    self._create_client_transactions_sheet(writer, client, transactions)
                    
                    # Client Summary Sheet
                    self._create_client_summary_sheet(writer, client, transactions)
                    
                    # Client Outstanding Balances
                    self._create_client_outstanding_sheet(writer, client, transactions)
                    
                    # Client Payment Summary
                    self._create_client_payment_summary(writer, client, transactions)
                else:
                    print("No transactions found for client, creating empty sheet...")
                    empty_df = pd.DataFrame({
                        'Message': [f'No transaction data available for {client.name}']
                    })
                    empty_df.to_excel(writer, sheet_name='No Data', index=False)
            
            print(f"Client Excel file created successfully at: {self.file_path}")
            return True
            
        except Exception as e:
            print(f"ERROR creating client Excel file: {str(e)}")
            import traceback
            print(f"Full traceback: {traceback.format_exc()}")
            return False
    
    def _create_client_transactions_sheet(self, writer, client, transactions):
        """Create client transaction history sheet"""
        print("Creating client transactions sheet...")
        data = []
        for transaction in transactions:
            data.append({
                'Date': transaction.date.strftime('%Y-%m-%d'),
                'Machine Model': str(transaction.machine_model),
                'Service Description': str(transaction.service_description),
                'Amount Charged (KES)': float(transaction.amount_charged),
                'Discount (KES)': float(transaction.discount),
                'Payment Method': str(transaction.get_payment_method_display()),
                'Payment Status': str(transaction.get_payment_status_display()),
                'Amount Paid (KES)': float(transaction.amount_paid),
                'Outstanding (KES)': float(transaction.outstanding_amount),
            })
        
        df = pd.DataFrame(data)
        if not df.empty:
            df = df.sort_values('Date', ascending=False)
        
        sheet_name = 'Transaction History'
        df.to_excel(writer, sheet_name=sheet_name, index=False)
        
        # Format the worksheet
        worksheet = writer.sheets[sheet_name]
        
        # Add client info at the top
        worksheet.insert_rows(0, 3)
        worksheet['A1'] = f"Client: {client.name}"
        worksheet['A2'] = f"Client ID: {client.client_id}"
        if client.contact_info:
            worksheet['A3'] = f"Contact: {client.contact_info}"
        
        print("Client transactions sheet created")
    
    def _create_client_summary_sheet(self, writer, client, transactions):
        """Create client summary sheet"""
        print("Creating client summary sheet...")
        
        # Calculate totals
        total_transactions = transactions.count()
        total_charged = sum(float(t.amount_charged) for t in transactions)
        total_discount = sum(float(t.discount) for t in transactions)
        total_paid = sum(float(t.amount_paid) for t in transactions)
        total_outstanding = sum(float(t.outstanding_amount) for t in transactions)
        
        # Payment status breakdown
        paid_count = transactions.filter(payment_status='paid').count()
        unpaid_count = transactions.filter(payment_status='unpaid').count()
        partial_count = transactions.filter(payment_status='partial').count()
        
        # Payment method breakdown
        payment_methods = {}
        for method in ['cash', 'paybill', 'send_money', 'bank_transfer']:
            count = transactions.filter(payment_method=method).count()
            if count > 0:
                payment_methods[method] = count
        
        # Create summary data
        summary_data = {
            'Metric': [
                'Client Name',
                'Client ID',
                'Total Transactions',
                'Total Amount Charged (KES)',
                'Total Discount (KES)',
                'Total Amount Paid (KES)',
                'Total Outstanding (KES)',
                'Paid Transactions',
                'Unpaid Transactions',
                'Partial Payments',
                'Member Since'
            ],
            'Value': [
                client.name,
                str(client.client_id),
                total_transactions,
                f"{total_charged:,.2f}",
                f"{total_discount:,.2f}",
                f"{total_paid:,.2f}",
                f"{total_outstanding:,.2f}",
                paid_count,
                unpaid_count,
                partial_count,
                client.created_at.strftime('%Y-%m-%d') if client.created_at else 'N/A'
            ]
        }
        
        df = pd.DataFrame(summary_data)
        
        sheet_name = 'Client Summary'
        df.to_excel(writer, sheet_name=sheet_name, index=False)
        
        print("Client summary sheet created")
    
    def _create_client_outstanding_sheet(self, writer, client, transactions):
        """Create client outstanding balances sheet"""
        print("Creating client outstanding balances sheet...")
        outstanding_transactions = [t for t in transactions if t.outstanding_amount > 0]
        
        data = []
        for transaction in outstanding_transactions:
            try:
                days_outstanding = (datetime.now().date() - transaction.date).days
            except:
                days_outstanding = 0
                
            data.append({
                'Date': transaction.date.strftime('%Y-%m-%d'),
                'Machine Model': str(transaction.machine_model),
                'Service Description': str(transaction.service_description),
                'Amount Charged (KES)': float(transaction.amount_charged),
                'Amount Paid (KES)': float(transaction.amount_paid),
                'Outstanding (KES)': float(transaction.outstanding_amount),
                'Days Outstanding': days_outstanding,
                'Payment Status': str(transaction.get_payment_status_display())
            })
        
        df = pd.DataFrame(data)
        if not df.empty:
            df = df.sort_values('Days Outstanding', ascending=False)
        
        sheet_name = 'Outstanding Balances'
        df.to_excel(writer, sheet_name=sheet_name, index=False)
        
        print("Client outstanding balances sheet created")
    
    def _create_client_payment_summary(self, writer, client, transactions):
        """Create client payment summary sheet"""
        print("Creating client payment summary sheet...")
        
        # Group by month
        monthly_data = {}
        for transaction in transactions:
            month_key = transaction.date.strftime('%Y-%m')
            if month_key not in monthly_data:
                monthly_data[month_key] = {
                    'Month': transaction.date.strftime('%B %Y'),
                    'Transactions': 0,
                    'Amount Charged': 0.0,
                    'Amount Paid': 0.0,
                    'Outstanding': 0.0
                }
            
            monthly_data[month_key]['Transactions'] += 1
            monthly_data[month_key]['Amount Charged'] += float(transaction.amount_charged)
            monthly_data[month_key]['Amount Paid'] += float(transaction.amount_paid)
            monthly_data[month_key]['Outstanding'] += float(transaction.outstanding_amount)
        
        # Convert to list and sort by month
        data = []
        for month in sorted(monthly_data.keys(), reverse=True):
            data.append(monthly_data[month])
        
        df = pd.DataFrame(data)
        
        sheet_name = 'Monthly Summary'
        df.to_excel(writer, sheet_name=sheet_name, index=False)
        
        print("Client payment summary sheet created")
    
    # Keep your existing methods (_create_main_sheet, _create_weekly_summary, etc.)
    # ... [rest of your existing methods remain unchanged]
    
    def get_file_info(self):
        """Get information about the Excel file"""
        if os.path.exists(self.file_path):
            stats = os.stat(self.file_path)
            return {
                'exists': True,
                'filename': self.filename,
                'last_modified': datetime.fromtimestamp(stats.st_mtime),
                'size': stats.st_size
            }
        return {'exists': False}