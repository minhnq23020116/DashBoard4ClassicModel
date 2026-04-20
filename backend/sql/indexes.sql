CREATE INDEX idx_orders_order_date ON orders (orderDate);
CREATE INDEX idx_orders_customer_number ON orders (customerNumber);
CREATE INDEX idx_orderdetails_product_code ON orderdetails (productCode);
CREATE INDEX idx_products_product_line ON products (productLine);
