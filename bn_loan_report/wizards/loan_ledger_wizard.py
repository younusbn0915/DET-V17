import io
import base64
from datetime import date, timedelta
from odoo import fields, models
from odoo.exceptions import UserError
from odoo.tools.misc import xlsxwriter

class LoanLedgerReport(models.TransientModel):
    _name = 'loan.ledger.report'
    _description = 'Loan Ledger Report Details'

    date_from = fields.Date(string='Start Date', required=True)
    date_to = fields.Date(string='End Date', required=True)
    partner_id = fields.Many2one('res.partner', string='Partner')

    def action_print_report(self):
        export_format = self.env.context.get('export_format')
        
        # Build domain for approved loans
        domain = [('state', '=', 'approve')]
        
        # Apply partner filter if specified
        if self.partner_id:
            domain.append(('vendor_id', '=', self.partner_id.id))
        
        # Get all approved loans for the selected partner(s)
        loan_records = self.env['hr.loan'].search(domain, order='vendor_id, payment_date asc')
        
        if not loan_records:
            raise UserError("No loan records found for the specified criteria.")
        
        # Group data by partner
        partners_data = {}
        total_report_balance = 0.0
        
        for loan in loan_records:
            partner_id = loan.vendor_id.id
            partner_name = loan.vendor_id.name
            
            if partner_id not in partners_data:
                partners_data[partner_id] = {
                    'partner_name': partner_name,
                    'loan_lines': [],
                    'partner_balance': 0.0,
                    'total_debit': 0.0,
                    'total_credit': 0.0
                }
            
            # Process loan disbursement - check if it's within date range
            if loan.payment_date >= self.date_from and loan.payment_date <= self.date_to:
                loan_journal_entry = self._get_loan_journal_entry(loan)
                partners_data[partner_id]['partner_balance'] += loan.total_amount
                partners_data[partner_id]['total_debit'] += loan.total_amount
                partners_data[partner_id]['loan_lines'].append({
                    'date': loan.payment_date,
                    'label': f'LOAN DISBURSEMENT - {loan.name}',
                    'debit': loan.total_amount,
                    'credit': 0.0,
                    'balance': partners_data[partner_id]['partner_balance'],
                    'journal': loan_journal_entry,
                })
            
            # Process loan repayments
            for loan_line in loan.loan_line_ids:
                if (loan_line.date >= self.date_from and 
                    loan_line.date <= self.date_to and 
                    loan_line.paid and loan_line.paid_amount > 0):
                    
                    partners_data[partner_id]['partner_balance'] -= loan_line.paid_amount
                    partners_data[partner_id]['total_credit'] += loan_line.paid_amount
                    
                    # Find related vendor bill journal for this repayment
                    repayment_journal = self._get_repayment_journal_entry(loan_line)
                    
                    partners_data[partner_id]['loan_lines'].append({
                        'date': loan_line.date,
                        'label': f'LOAN REPAYMENT - {loan.name}',
                        'debit': 0.0,
                        'credit': loan_line.paid_amount,
                        'balance': partners_data[partner_id]['partner_balance'],
                        'journal': repayment_journal,
                    })
        
        # Filter out partners with no loan lines within the date range
        partners_data = {k: v for k, v in partners_data.items() if v['loan_lines']}
        
        if not partners_data:
            raise UserError("No loan transactions found within the specified date range.")
        
        # Sort loan lines within each partner by date and calculate totals
        for partner_id, partner_data in partners_data.items():
            partner_data['loan_lines'] = sorted(partner_data['loan_lines'], key=lambda x: x['date'])
            total_report_balance += partner_data['partner_balance']
        
        data = {
            'date_from': self.date_from,
            'date_to': self.date_to,
            'partners_data': partners_data,
            'total_report_balance': total_report_balance,
            'selected_partner': self.partner_id.name if self.partner_id else 'All Partners',
            'total_partners': len(partners_data),
        }
        
        # Handle output based on format
        if export_format == 'pdf':
            return self._generate_pdf(data)
        return self._generate_excel(data)
    
    def _get_loan_journal_entry(self, loan):
        """Get journal entry reference for loan disbursement"""
        # Search for account move related to this loan disbursement
        move = self.env['account.move'].search([
            ('line_ids.loan_id', '=', loan.id),
            ('state', '=', 'posted')
        ], limit=1)
        
        if move:
            return f"{move.name} ({move.journal_id.name})"
        return "No Journal Entry"
    
    def _get_repayment_journal_entry(self, loan_line):
        """Get journal entry reference for loan repayment (vendor bill)"""
        # Search for vendor bills that have Loan Service product for this vendor
        product = self.env['product.product'].search([('name', '=', 'Loan Service')], limit=1)
        if not product:
            return "No Journal Entry"
        
        # Search for account move (vendor bill) with loan service product for this vendor
        # within a reasonable date range around the repayment date
        date_from = loan_line.date - timedelta(days=7)  # 7 days before
        date_to = loan_line.date + timedelta(days=7)    # 7 days after
        
        moves = self.env['account.move'].search([
            ('partner_id', '=', loan_line.vendor_id.id),
            ('move_type', '=', 'in_invoice'),
            ('state', '=', 'posted'),
            ('line_ids.product_id', '=', product.id),
            ('date', '>=', date_from),
            ('date', '<=', date_to)
        ], limit=1)
        
        if moves:
            return f"{moves.name} ({moves.journal_id.name})"
        return "No Journal Entry"
    
    def _generate_pdf(self, data):
        # For PDF, we need to pass individual partner data
        pdf_actions = []
        for partner_id, partner_data in data['partners_data'].items():
            pdf_data = {
                'date_from': data['date_from'],
                'date_to': data['date_to'],
                'partner_name': partner_data['partner_name'],
                'loan_lines': partner_data['loan_lines'],
                'partner_balance': partner_data['partner_balance'],
                'total_debit': partner_data.get('total_debit', 0.0),
                'total_credit': partner_data.get('total_credit', 0.0),
            }
        
        # For multiple partners, generate combined report
        combined_data = {
            'date_from': data['date_from'],
            'date_to': data['date_to'],
            'selected_partner': data['selected_partner'],
            'partners_data': data['partners_data'],
            'total_report_balance': data['total_report_balance'],
            'total_partners': data['total_partners']
        }
        
        return self.env.ref('bn_loan_report.action_loan_ledger_report_pdf').report_action(self, data=combined_data)
    
    def _generate_excel(self, data):
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output)
        sheet = workbook.add_worksheet('Loan Ledger Report')
        
        # Define formatting
        title_format = workbook.add_format({
            'bold': True,
            'font_size': 18,
            'align': 'center',
            'valign': 'vcenter',
            'text_wrap': True
        })
        
        header_format = workbook.add_format({
            'bold': True,
            'align': 'center',
            'valign': 'vcenter',
            'border': 1,
            'bg_color': '#D3D3D3'
        })
        
        partner_header_format = workbook.add_format({
            'bold': True,
            'font_size': 14,
            'align': 'left',
            'valign': 'vcenter',
            'bg_color': '#E6E6FA'
        })
        
        text_format = workbook.add_format({
            'align': 'left',
            'valign': 'vcenter',
            'border': 1
        })
        
        date_format = workbook.add_format({
            'num_format': 'dd-mm-yyyy',
            'align': 'center',
            'valign': 'vcenter',
            'border': 1
        })
        
        number_format = workbook.add_format({
            'num_format': '#,##0.00',
            'align': 'right',
            'valign': 'vcenter',
            'border': 1
        })
        
        total_format = workbook.add_format({
            'bold': True,
            'align': 'right',
            'valign': 'vcenter',
            'border': 1,
            'bg_color': '#D3D3D3'
        })
        
        grand_total_format = workbook.add_format({
            'bold': True,
            'font_size': 12,
            'align': 'right',
            'valign': 'vcenter',
            'border': 1,
            'bg_color': '#FFD700'  # Gold background
        })
        
        # Set column widths
        sheet.set_column('A:A', 15)  # Date
        sheet.set_column('B:B', 40)  # Label
        sheet.set_column('C:C', 15)  # Debit
        sheet.set_column('D:D', 15)  # Credit
        sheet.set_column('E:E', 15)  # Balance
        sheet.set_column('F:F', 25)  # Journal
        
        # Title and headers
        sheet.merge_range('A1:F1', 'Loan Ledger Report', title_format)
        
        # Report criteria
        sheet.write('A3', 'Date From:', partner_header_format)
        sheet.write('B3', data["date_from"].strftime("%d-%m-%Y"), text_format)
        sheet.write('C3', 'Date To:', partner_header_format)
        sheet.write('D3', data["date_to"].strftime("%d-%m-%Y"), text_format)
        sheet.write('A4', 'Partner(s):', partner_header_format)
        sheet.merge_range('B4:F4', data['selected_partner'], text_format)
        
        row = 6  # Starting row for partner data
        grand_total_debit = 0.0
        grand_total_credit = 0.0
        
        # Iterate through partners data
        for partner_id, partner_data in data['partners_data'].items():
            # Skip partners with no loan lines
            if not partner_data['loan_lines']:
                continue
                
            # Partner header
            sheet.merge_range(f'A{row}:F{row}', f"Partner: {partner_data['partner_name']}", partner_header_format)
            row += 1
            
            # Table headers for this partner
            headers = ['Date', 'Label', 'Debit', 'Credit', 'Balance', 'Journal']
            for col_num, header in enumerate(headers):
                sheet.write(row, col_num, header, header_format)
            row += 1
            
            # Data rows for this partner
            for line in partner_data['loan_lines']:
                sheet.write(row, 0, line['date'], date_format)
                sheet.write(row, 1, line['label'], text_format)
                sheet.write(row, 2, line['debit'] if line['debit'] > 0 else '', number_format)
                sheet.write(row, 3, line['credit'] if line['credit'] > 0 else '', number_format)
                sheet.write(row, 4, line['balance'], number_format)
                sheet.write(row, 5, line['journal'], text_format)
                row += 1
            
            # Partner totals row
            sheet.merge_range(f'A{row}:B{row}', 'Total', total_format)
            sheet.write(row, 2, partner_data['total_debit'], total_format)
            sheet.write(row, 3, partner_data['total_credit'], total_format)
            sheet.write(row, 4, partner_data['partner_balance'], total_format)
            sheet.write(row, 5, '', total_format)  # Empty for Journal column
            row += 1
            
            # Accumulate grand totals
            grand_total_debit += partner_data['total_debit']
            grand_total_credit += partner_data['total_credit']
            
            # Add spacing between partners
            row += 2
        
        # Grand totals row
        sheet.merge_range(f'A{row}:B{row}', 'Grand Total', grand_total_format)
        sheet.write(row, 2, grand_total_debit, grand_total_format)
        sheet.write(row, 3, grand_total_credit, grand_total_format)
        sheet.write(row, 4, data['total_report_balance'], grand_total_format)
        sheet.write(row, 5, '', grand_total_format)  # Empty for Journal column
        
        workbook.close()
        output.seek(0)
        
        # Encode the Excel file to Base64
        xlsx_data = base64.b64encode(output.getvalue()).decode('utf-8')
        output.close()
        
        # Create an attachment and return the download action
        attachment = self.env['ir.attachment'].create({
            'name': 'Loan_Ledger_Report.xlsx',
            'type': 'binary',
            'datas': xlsx_data,
            'store_fname': 'Loan_Ledger_Report.xlsx',
            'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        })
        
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'self',
        }