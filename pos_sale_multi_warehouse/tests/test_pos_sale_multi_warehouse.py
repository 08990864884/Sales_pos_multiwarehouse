from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestPosSaleMultiWarehouse(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env["res.partner"].create({"name": "Multi Warehouse Customer"})
        cls.product = cls.env["product.product"].create(
            {
                "name": "Multi Warehouse Product",
                "type": "product",
                "list_price": 100.0,
            }
        )
        cls.warehouse_a = cls.env["stock.warehouse"].search(
            [("company_id", "=", cls.env.company.id)],
            limit=1,
        )
        cls.warehouse_b = cls.env["stock.warehouse"].create(
            {
                "name": "Test Shop Warehouse",
                "code": "TSH",
                "company_id": cls.env.company.id,
            }
        )
        cls.env["stock.quant"]._update_available_quantity(
            cls.product,
            cls.warehouse_a.lot_stock_id,
            5.0,
        )
        cls.env["stock.quant"]._update_available_quantity(
            cls.product,
            cls.warehouse_b.lot_stock_id,
            5.0,
        )

    def test_sales_order_lines_create_moves_from_selected_warehouses(self):
        order = self.env["sale.order"].create(
            {
                "partner_id": self.partner.id,
                "warehouse_id": self.warehouse_a.id,
                "is_multi_warehouse": True,
                "order_line": [
                    (
                        0,
                        0,
                        {
                            "product_id": self.product.id,
                            "product_uom_qty": 5.0,
                            "warehouses_id": self.warehouse_a.id,
                        },
                    ),
                    (
                        0,
                        0,
                        {
                            "product_id": self.product.id,
                            "product_uom_qty": 5.0,
                            "warehouses_id": self.warehouse_b.id,
                        },
                    ),
                ],
            }
        )

        order.action_send_to_cashier()
        self.assertFalse(order.picking_ids)
        order._confirm_for_cashier_delivery()

        source_warehouses = order.order_line.move_ids.mapped("location_id.warehouse_id")
        self.assertIn(self.warehouse_a, source_warehouses)
        self.assertIn(self.warehouse_b, source_warehouses)
        self.assertEqual(
            order.order_line.filtered(lambda line: line.warehouses_id == self.warehouse_a).move_ids.location_id.warehouse_id,
            self.warehouse_a,
        )
        self.assertEqual(
            order.order_line.filtered(lambda line: line.warehouses_id == self.warehouse_b).move_ids.location_id.warehouse_id,
            self.warehouse_b,
        )
