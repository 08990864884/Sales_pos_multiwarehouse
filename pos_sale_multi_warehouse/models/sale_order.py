from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError


class SaleOrder(models.Model):
    _inherit = "sale.order"

    is_multi_warehouse = fields.Boolean(
        string="Multi Warehouse",
        copy=False,
        help="Allow each sales order line to be fulfilled from a different warehouse.",
    )

    @api.onchange("warehouse_id", "is_multi_warehouse")
    def _onchange_multi_warehouse_defaults(self):
        for order in self:
            if not order.is_multi_warehouse:
                order.order_line.warehouses_id = order.warehouse_id
            else:
                for line in order.order_line.filtered(lambda sale_line: not sale_line.warehouses_id):
                    line.warehouses_id = order.warehouse_id

    def _cashier_checker_force_delivery_route(self):
        multi_orders = self.filtered(lambda order: order.is_multi_warehouse or order._has_line_warehouses())
        if multi_orders:
            multi_orders._sync_line_warehouses()
            multi_orders._force_line_warehouse_delivery_routes()
        regular_orders = self - multi_orders
        if regular_orders:
            return super(SaleOrder, regular_orders)._cashier_checker_force_delivery_route()
        return True

    def _cashier_checker_force_pos_route(self, route=False):
        multi_orders = self.filtered(lambda order: order.is_multi_warehouse or order._has_line_warehouses())
        if multi_orders:
            multi_orders._sync_line_warehouses()
            multi_orders._force_line_warehouse_pos_routes()
        regular_orders = self - multi_orders
        if regular_orders:
            return super(SaleOrder, regular_orders)._cashier_checker_force_pos_route(route=route)
        return True

    def _force_line_warehouse_pos_routes(self):
        for order in self:
            stock_lines = order.order_line.filtered(
                lambda line: not line.display_type and line.product_id.type in ("product", "consu")
            )
            missing_route_lines = stock_lines.filtered(lambda line: not line._get_pos_fulfillment_route())
            if missing_route_lines:
                warehouses = missing_route_lines.mapped("warehouses_id") or missing_route_lines.mapped("sol_warehouse_id") or order.warehouse_id
                raise UserError(
                    _(
                        "Please configure an active sale-selectable POS route for these warehouses: %s.",
                        ", ".join(warehouses.mapped("display_name")),
                    )
                )
            for line in stock_lines:
                line.route_id = line._get_pos_fulfillment_route()
        return True

    def _force_line_warehouse_delivery_routes(self):
        for order in self:
            stock_lines = order.order_line.filtered(
                lambda line: not line.display_type and line.product_id.type in ("product", "consu")
            )
            missing_route_lines = stock_lines.filtered(lambda line: not line._get_fulfillment_warehouse().delivery_route_id)
            if missing_route_lines:
                warehouses = missing_route_lines.mapped("warehouses_id") or missing_route_lines.mapped("sol_warehouse_id") or order.warehouse_id
                raise UserError(
                    _(
                        "Please configure a delivery route for these warehouses: %s.",
                        ", ".join(warehouses.mapped("display_name")),
                    )
                )
            for line in stock_lines:
                line.route_id = line._get_fulfillment_warehouse().delivery_route_id
        return True

    def _has_line_warehouses(self):
        self.ensure_one()
        return any(
            line._get_fulfillment_warehouse() and line._get_fulfillment_warehouse() != self.warehouse_id
            for line in self.order_line.filtered(lambda sale_line: not sale_line.display_type)
        )

    def _sync_line_warehouses(self):
        for order in self:
            fallback_warehouse = order.warehouse_id
            lines = order.order_line.filtered(
                lambda line: not line.display_type and line.product_id.type in ("product", "consu")
            )
            for line in lines:
                line._sync_warehouse_aliases()
                if not line._get_fulfillment_warehouse():
                    line.warehouses_id = fallback_warehouse
                    line.sol_warehouse_id = fallback_warehouse
                elif not order.is_multi_warehouse and line._get_fulfillment_warehouse() == fallback_warehouse:
                    line.warehouses_id = fallback_warehouse
                    line.sol_warehouse_id = fallback_warehouse
        return True


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    is_sale_warehouse = fields.Boolean(
        string="Use Line Warehouse",
        related="order_id.is_multi_warehouse",
        readonly=True,
    )
    warehouses_id = fields.Many2one(
        "stock.warehouse",
        string="Fulfillment Warehouse",
        check_company=True,
        copy=True,
        help="Warehouse that will fulfill this sales order line.",
    )
    sol_warehouse_id = fields.Many2one(
        "stock.warehouse",
        string="Fulfillment Warehouse",
        check_company=True,
        copy=True,
        help="Warehouse that will fulfill this sales order line.",
    )

    @api.onchange("product_id", "order_id", "order_id.warehouse_id", "order_id.is_multi_warehouse")
    def _onchange_warehouses_id(self):
        for line in self:
            if line.display_type:
                continue
            line._sync_warehouse_aliases()
            if not line._get_fulfillment_warehouse():
                line.warehouses_id = line.order_id.warehouse_id
                line.sol_warehouse_id = line.order_id.warehouse_id

    @api.onchange("warehouses_id")
    def _onchange_warehouses_id_alias(self):
        for line in self:
            if line.warehouses_id:
                line.sol_warehouse_id = line.warehouses_id

    @api.onchange("sol_warehouse_id")
    def _onchange_sol_warehouse_id_alias(self):
        for line in self:
            if line.sol_warehouse_id:
                line.warehouses_id = line.sol_warehouse_id

    @api.constrains("warehouses_id", "sol_warehouse_id", "company_id")
    def _check_warehouse_company(self):
        for line in self.filtered(lambda sale_line: sale_line._get_fulfillment_warehouse()):
            warehouse = line._get_fulfillment_warehouse()
            warehouse_company = warehouse.company_id
            if warehouse_company and warehouse_company != line.company_id:
                raise ValidationError(
                    _(
                        "Warehouse %(warehouse)s belongs to %(warehouse_company)s, "
                        "but the sales order line belongs to %(line_company)s.",
                        warehouse=warehouse.display_name,
                        warehouse_company=warehouse_company.display_name,
                        line_company=line.company_id.display_name,
                    )
                )

    def _prepare_procurement_values(self, group_id=False):
        values = super()._prepare_procurement_values(group_id=group_id)
        self.ensure_one()
        warehouse = self._get_fulfillment_warehouse() or self.order_id.warehouse_id
        if warehouse:
            values["warehouse_id"] = warehouse
        return values

    def _get_fulfillment_warehouse(self):
        self.ensure_one()
        return self.warehouses_id or self.sol_warehouse_id

    def _get_pos_fulfillment_route(self):
        self.ensure_one()
        warehouse = self._get_fulfillment_warehouse() or self.order_id.warehouse_id
        if not warehouse:
            return self.env["stock.route"]
        rules = self.env["stock.rule"].search(
            [
                ("location_src_id", "=", warehouse.lot_stock_id.id),
                ("route_id.active", "=", True),
                ("route_id.sale_selectable", "=", True),
                ("route_id.company_id", "in", [False, self.company_id.id]),
            ]
        )
        pos_routes = rules.mapped("route_id").filtered(
            lambda route: "pos" in route.name.lower()
        )
        warehouse_routes = pos_routes.filtered(
            lambda route: warehouse.name.lower() in route.name.lower()
        )
        return warehouse_routes[:1] or pos_routes[:1]

    def _sync_warehouse_aliases(self):
        for line in self:
            if line.warehouses_id and not line.sol_warehouse_id:
                line.sol_warehouse_id = line.warehouses_id
            elif line.sol_warehouse_id and not line.warehouses_id:
                line.warehouses_id = line.sol_warehouse_id
        return True
