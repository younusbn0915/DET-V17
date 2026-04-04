import io
import base64
from datetime import date
from odoo import fields, models
from odoo.exceptions import UserError
from odoo.tools.misc import xlsxwriter

class LoanReport(models.TransientModel):
    _name = 'loan.report'
    _description='Loan Report Details'

    date_from = fields.Date(string='Start Date',required=True)
    date_to = fields.Date(string='End Date',required=True)
    with_zero = fields.Boolean(string='With Zero Balance', default=False)
    vendor_ids = fields.Many2many('res.partner',string='Vendor IDs')
    
    
    def action_print_report(self):
        export_format = self.env.context.get('export_format')
        
        domain = [('state', 'in', ['approve','cancel'])]
        
        if self.date_from:
            domain.append(('payment_date', '>=', self.date_from))
        if self.date_to:
            domain.append(('payment_date', '<=', self.date_to))
        if self.vendor_ids:
            domain.append(('vendor_id', 'in', self.vendor_ids.ids))
        if not self.with_zero:
            domain.append(('balance_amount', '!=', 0))
            
        # raise UserError(str(domain))
    
        records = self.env['hr.loan'].search_read(
            domain,
            ['name','vendor_id', 'payment_date',  'total_amount', 'balance_amount', 'state'],
            order='payment_date asc'
        )

        # raise UserError(str(records))
        
        loan_starting_date = ''
        
        for record in records:
            loan = self.env['hr.loan'].browse(record['id'])
            
            loan_line_ids = loan.loan_line_ids
            
            current_paid_to_date = 0
            
            for lone_line in loan_line_ids:
                # if lone_line.date  <= self.date_to and lone_line.paid:
                if lone_line.date  <= self.date_to:
                    # current_paid_to_date += lone_line.amount
                    current_paid_to_date += lone_line.paid_amount
            
            loan_starting_date = loan_line_ids[0].date
            
            record['total_paid_amount'] = current_paid_to_date
            record['balance_amount'] = record['total_amount'] - current_paid_to_date
            record['deduction_date'] = loan_starting_date
            record['total_installment'] = len(loan_line_ids)
        
        # raise UserError(str(records))
        
        data = {
            'date_from': self.date_from,
            'date_to': self.date_to,
            'records': records,
        }
    
        # Handle output based on format
        if export_format == 'pdf':
            return self._generate_pdf(data)        
        return self._generate_excel(data)
        
    def _generate_pdf(self, records):
        # Logic to generate a PDF from records
        # Example: Use `report` service to render a PDF
        return self.env.ref('bn_loan_report.action_loan_report_pdf').report_action(self, data=records)
    
    def _generate_excel(self, data):
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output)
        sheet = workbook.add_worksheet('Loan Report')
        # Define formatting
        title_format = workbook.add_format({
            'bold': True,
            'font_size': 16,
            'align': 'center',
            'valign': 'vcenter',
            'text_wrap': True
        })
        subheader_format = workbook.add_format({
            'bold': True,
            'font_size': 12,
            'align': 'center',
            'valign': 'vcenter',
            'text_wrap': True
        })
        text_format = workbook.add_format({'align': 'left', 'valign': 'vcenter', 'border': 1})
        date_format = workbook.add_format({'num_format': 'yyyy-mm-dd', 'align': 'center', 'valign': 'vcenter', 'border': 1})
        number_format = workbook.add_format({'num_format': '#,##0.00', 'align': 'right', 'valign': 'vcenter', 'border': 1})
        bold_format = workbook.add_format({'bold': True, 'align': 'center', 'valign': 'vcenter', 'border': 1})
        
        # Merge cells for the title
        sheet.merge_range('A1:K1', 'Loan Report', title_format)

        # Write subheader for Start Date and End Date
        start_date = data['date_from'].strftime('%Y-%m-%d') if data['date_from'] else ''
        end_date = data['date_to'].strftime('%Y-%m-%d') if data['date_to'] else ''
        sheet.merge_range('A2:K2', f"Start Date: {start_date}   End Date: {end_date}", subheader_format)

        # Add spacing before the table
        sheet.write_blank('A3', '', text_format)

        # Set column widths
        sheet.set_column('A:A', 5)   # Sr No
        sheet.set_column('B:B', 20)  # Name
        sheet.set_column('C:C', 20)  # Employee Name
        sheet.set_column('D:D', 20)  # Department
        sheet.set_column('E:E', 15)  # No of Installments
        sheet.set_column('F:F', 18)  # Loan Disbursement Date
        sheet.set_column('G:G', 18)  # Deduction Start Date
        sheet.set_column('H:H', 15)  # Total Loan Amount
        sheet.set_column('I:I', 15)  # Total Paid Amount
        sheet.set_column('J:J', 15)  # Balance Amount
        sheet.set_column('K:K', 10)  # State

        # Write headers for the table
        headers = [
            'Sr No', 'Name', 'Employee Name', 'Department', 'No of Installments',
            'Loan Disbursement Date', 'Deduction Start Date', 'Total Loan Amount',
            'Total Paid Amount', 'Balance Amount', 'State'
        ]
        
        for col_num, header in enumerate(headers):
            sheet.write(3, col_num, header, bold_format)
            
        # Write data rows
        for row_num, record in enumerate(data['records'], start=4):  # Data starts after header rows
            sheet.write(row_num, 0, row_num - 3, text_format)  # Sr No
            sheet.write(row_num, 1, record['name'], text_format)  # Name
            sheet.write(row_num, 2, record['vendor_id'][1] if record['vendor_id'] else '', text_format)  # Vendor Name
            sheet.write(row_num, 4, record['total_installment'], text_format)  # No of Installments
            sheet.write(row_num, 5, record['payment_date'], date_format)  # Loan Disbursement Date
            sheet.write(row_num, 6, record['deduction_date'], date_format)  # Deduction Start Date
            sheet.write(row_num, 7, record['total_amount'], number_format)  # Total Loan Amount
            sheet.write(row_num, 8, record['total_paid_amount'], number_format)  # Total Paid Amount
            sheet.write(row_num, 9, record['balance_amount'], number_format)  # Balance Amount
            sheet.write(row_num, 10, record['state'], text_format)  # State

        workbook.close()
        output.seek(0)
    
        # Encode the Excel file to Base64
        xlsx_data = base64.b64encode(output.getvalue()).decode('utf-8')
        output.close()

        # Create an attachment and return the download action
        attachment = self.env['ir.attachment'].create({
            'name': 'Loan_Report.xlsx',
            'type': 'binary',
            'datas': xlsx_data,
            'store_fname': 'Loan_Report.xlsx',
            'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        })


        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'self',
        }