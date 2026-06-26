from odoo import models


class StockPicking(models.Model):
    _inherit = "stock.picking"

    def _create_picking_from_pos_order_lines(self, location_dest_id, lines, picking_type, partner=False):
        warehouse_lines = {}
        fallback_lines = self.env["pos.order.line"]
        for line in lines:
            sale_line = line.sale_order_line_id
            warehouse = sale_line and sale_line._get_fulfillment_warehouse()
            if warehouse:
                warehouse_lines.setdefault(warehouse, self.env["pos.order.line"])
                warehouse_lines[warehouse] |= line
            else:
                fallback_lines |= line

        if not warehouse_lines:
            return super()._create_picking_from_pos_order_lines(
                location_dest_id, lines, picking_type, partner=partner
            )

        pickings = self.env["stock.picking"]
        for warehouse, wh_lines in warehouse_lines.items():
            wh_picking_type = warehouse.pos_type_id or picking_type
            wh_location_dest_id = (
                partner.property_stock_customer.id
                if partner and partner.property_stock_customer
                else wh_picking_type.default_location_dest_id.id or location_dest_id
            )
            pickings |= super()._create_picking_from_pos_order_lines(
                wh_location_dest_id, wh_lines, wh_picking_type, partner=partner
            )
        if fallback_lines:
            pickings |= super()._create_picking_from_pos_order_lines(
                location_dest_id, fallback_lines, picking_type, partner=partner
            )
        return pickings
