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
    
    def _create_main_sheet(self, writer, transactions):
        """Create main transactions sheet"""
        print("Creating main transactions sheet...")
        data = []
        for transaction in transactions:
            data.append({
                'Date': transaction.date.strftime('%Y-%m-%d'),
                'Client Name': str(transaction.client.name),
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
            df = df.sort_values('Date')
        df.to_excel(writer, sheet_name='All Transactions', index=False)
        print("Main transactions sheet created")
    
    def _create_weekly_summary(self, writer, transactions):
        """Create weekly summary sheet"""
        print("Creating weekly summary sheet...")
        weekly_data = {}
        
        for transaction in transactions:
            week_start = transaction.date - timedelta(days=transaction.date.weekday())
            week_key = week_start.strftime('%Y-%m-%d')
            
            if week_key not in weekly_data:
                weekly_data[week_key] = {
                    'Week Starting': week_start.strftime('%Y-%m-%d'),
                    'Total Transactions': 0,
                    'Total Amount Charged': 0.0,
                    'Total Discount': 0.0,
                    'Total Received': 0.0,
                    'Total Outstanding': 0.0
                }
            
            weekly_data[week_key]['Total Transactions'] += 1
            weekly_data[week_key]['Total Amount Charged'] += float(transaction.amount_charged)
            weekly_data[week_key]['Total Discount'] += float(transaction.discount)
            weekly_data[week_key]['Total Received'] += float(transaction.amount_paid)
            weekly_data[week_key]['Total Outstanding'] += float(transaction.outstanding_amount)
        
        data = []
        for week in sorted(weekly_data.keys()):
            data.append(weekly_data[week])
        
        df = pd.DataFrame(data)
        if not df.empty:
            df = df.sort_values('Week Starting')
        df.to_excel(writer, sheet_name='Weekly Summary', index=False)
        print("Weekly summary sheet created")
    
    def _create_outstanding_sheet(self, writer, transactions):
        """Create outstanding balances sheet"""
        print("Creating outstanding balances sheet...")
        outstanding_transactions = [t for t in transactions if t.outstanding_amount > 0]
        
        data = []
        for transaction in outstanding_transactions:
            try:
                days_outstanding = (datetime.now().date() - transaction.date).days
            except:
                days_outstanding = 0
                
            data.append({
                'Date': transaction.date.strftime('%Y-%m-%d'),
                'Client Name': str(transaction.client.name),
                'Machine Model': str(transaction.machine_model),
                'Service Description': str(transaction.service_description),
                'Amount Charged (KES)': float(transaction.amount_charged),
                'Amount Paid (KES)': float(transaction.amount_paid),
                'Outstanding (KES)': float(transaction.outstanding_amount),
                'Days Outstanding': days_outstanding
            })
        
        df = pd.DataFrame(data)
        if not df.empty:
            df = df.sort_values('Days Outstanding', ascending=False)
        df.to_excel(writer, sheet_name='Outstanding Balances', index=False)
        print("Outstanding balances sheet created")
    
    def _create_client_summary(self, writer, transactions):
        """Create client summary sheet"""
        print("Creating client summary sheet...")
        client_data = {}
        
        for transaction in transactions:
            client_id = str(transaction.client.client_id)
            if client_id not in client_data:
                client_data[client_id] = {
                    'Client Name': str(transaction.client.name),
                    'Total Transactions': 0,
                    'Total Amount Charged': 0.0,
                    'Total Discount': 0.0,
                    'Total Paid': 0.0,
                    'Current Outstanding': 0.0,
                    'Last Transaction': transaction.date.strftime('%Y-%m-%d')
                }
            
            client_data[client_id]['Total Transactions'] += 1
            client_data[client_id]['Total Amount Charged'] += float(transaction.amount_charged)
            client_data[client_id]['Total Discount'] += float(transaction.discount)
            client_data[client_id]['Total Paid'] += float(transaction.amount_paid)
            client_data[client_id]['Current Outstanding'] += float(transaction.outstanding_amount)
            
            # Update last transaction date if newer
            current_last = datetime.strptime(client_data[client_id]['Last Transaction'], '%Y-%m-%d').date()
            if transaction.date > current_last:
                client_data[client_id]['Last Transaction'] = transaction.date.strftime('%Y-%m-%d')
        
        data = list(client_data.values())
        df = pd.DataFrame(data)
        if not df.empty:
            df = df.sort_values('Current Outstanding', ascending=False)
        df.to_excel(writer, sheet_name='Client Summary', index=False)
        print("Client summary sheet created")
    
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