from odoo import models, fields, api
from datetime import date,datetime
import logging
_logger = logging.getLogger(__name__)
from odoo.exceptions import UserError
from odoo import _

class Stock_Move_Stock_quant(models.Model):
    _inherit = 'stock.move'

    quant_ids =fields.Many2one('stock.quant',string='Adjustment',index=True,)
    quant_id_int = fields.Integer('quant_id_int')

class StockQuantInherit(models.Model):
    _inherit = 'stock.quant'

    back_date = fields.Date('Back Date')
    quant_id = fields.Integer('quant_id')

    def _get_inventory_fields_write(self):
        rec = super(StockQuantInherit,self)._get_inventory_fields_write()
        rec.append('back_date')
        return rec 

    def _get_inventory_move_values(
        self, 
        qty, 
        location_id, 
        location_dest_id, 
        # out=False, 
        package_id=False, 
        package_dest_id=False  
    ):
        
        rec = super(StockQuantInherit, self)._get_inventory_move_values(
            qty, 
            location_id, 
            location_dest_id, 
            # out=out, 
            package_id=package_id, 
            package_dest_id=package_dest_id
    )
    
        if self.id:
            rec['quant_ids'] = self.id
            rec['quant_id_int'] = self.quant_id
        return rec

    # def action_apply_inventory(self):
    #     self.quant_id += 1 
    #     rec = super(StockQuantInherit,self).action_apply_inventory()
    #     temp = self.id

        
    #     moveObj = self.env['stock.move'].search([('quant_ids','=',temp),('quant_id_int','=',self.quant_id)])
    #     accmoveObj = self.env['account.move'].search([('stock_move_id','in',moveObj.ids)])

    #     for acc_mv in accmoveObj:
    #         acc_mv.button_draft()
    #         acc_mv.name = False
    #         acc_mv.date = self.back_date
    #         acc_mv.action_post()

    #     for move in moveObj:
    #             move.update({
    #                 'date':self.back_date,
    #             })
    #             valuationObj = self.env['stock.valuation.layer'].search([('stock_move_id','=',move.id)])
                
    #             for val in valuationObj:
    #                 _logger.info("==============va==========%s",val.create_date)
    #                 self.env.cr.execute('update stock_valuation_layer set create_date=%s where id=%s', (self.back_date, val.id))                 
    #                 _logger.info("==============va==========%s",val.create_date)


    #             movelineObj = self.env['stock.move.line'].search([('move_id','=',move.id)])

    #             for move_line in movelineObj:
    #                     move_line.update({
    #                     'date':self.back_date,
    #                 })
                
    def action_apply_inventory(self):
        # Validate back_date exists and is a valid datetime
        if not self.back_date:
            raise UserError(_("Back date is required for inventory adjustment!"))
        
        self.quant_id += 1 
        rec = super(StockQuantInherit, self).action_apply_inventory()
        temp = self.id

        moveObj = self.env['stock.move'].search([('quant_ids','=',temp),('quant_id_int','=',self.quant_id)])
        accmoveObj = self.env['account.move'].search([('stock_move_id','in',moveObj.ids)])

        for acc_mv in accmoveObj:
            acc_mv.button_draft()
            acc_mv.name = False
            acc_mv.date = self.back_date
            acc_mv.action_post()

        for move in moveObj:
            move.write({'date': self.back_date})
            
            valuationObj = self.env['stock.valuation.layer'].search([('stock_move_id','=',move.id)])
            
            for val in valuationObj:
                # Use ORM write instead of raw SQL to ensure proper type conversion
                val.write({'create_date': self.back_date})
                
            movelineObj = self.env['stock.move.line'].search([('move_id','=',move.id)])
            for move_line in movelineObj:
                move_line.write({'date': self.back_date})

class PickingBackDateStockQuant(models.TransientModel):
    _name = 'stock.quant.backdate.wiz'
    _description = "Quant Backdate Wizard"

    date =  fields.Datetime('Date', default=fields.Datetime.now)
    quant_ids = fields.Many2many('stock.quant')

    def change_to_backdate_wizard(self):
        active_ids = self.env.context.get('active_ids')
        active_record = self.env[self.env.context.get('active_model')].browse(self.env.context.get('active_id'))

        return{
                'name': 'Backdate Transfer',
                'res_model': 'stock.picking.backdate.wiz',
                'view_mode': 'form',
                'view_id': self.env.ref('stock_picking_backdate_all.stock_picking_backdate_wiz_view_form').id,
                'context': {
                    'default_quant_ids': [(6, 0, active_ids)],
                },
                'target': 'new',
                'type': 'ir.actions.act_window'
            }


    def change_to_backdate_quant(self):
        # raise UserError([self,'teadsasd',self.quant_ids])
        for quant in self.quant_ids:
            moveObj = self.env['stock.move'].search([('id','=',quant.id)])
            accmoveObj = self.env['account.move'].search([('stock_move_id','in',moveObj.ids)])
            
            # raise UserError([moveObj,accmoveObj])
            for acc_mv in accmoveObj:
                acc_mv.button_draft()
                acc_mv.name = False
                acc_mv.date = self.date
                acc_mv.action_post()
        
            for move in moveObj:
                move.update({
                    'date':self.date,
                })
                valuationObj = self.env['stock.valuation.layer'].search([('stock_move_id','=',move.id)])
                
                for val in valuationObj:
                    _logger.info("==============va==========%s",val.create_date)
                    self.env.cr.execute('update stock_valuation_layer set create_date=%s where id=%s', (self.date, val.id))                 
                    _logger.info("==============va==========%s",val.create_date)


                movelineObj = self.env['stock.move.line'].search([('move_id','=',move.id)])

                for move_line in movelineObj:
                        move_line.update({
                        'date':self.date,
                    })
                
                quant.update({
                    'scheduled_date':self.date,
                     })
