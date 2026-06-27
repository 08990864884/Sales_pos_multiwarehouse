{
    "name": "POS Sale Multi Warehouse",
    "version": "16.0.1.0.0",
    "category": "Sales/Point of Sale",
    "author": "Abdurrachman Basurroh",
    "summary": "Use different warehouses per sales order line paid through POS",
    "description": """
Split POS stock movements by the warehouse selected on each sales order line.

This module supports the cashier and checker workflow when a quotation is paid
from Point of Sale, while keeping fulfillment per warehouse. POS payments use
POS routes, and direct POS pickings are split by the originating sales order
line warehouse.
""",
    "license": "LGPL-3",
    "depends": ["sale_cashier_checker", "sale_stock"],
    "data": [
        "views/sale_order_views.xml",
    ],
    "images": [
        "static/description/cover.png",
    ],
    "installable": True,
    "application": False,
}
