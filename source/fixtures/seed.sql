USE dw;

INSERT IGNORE INTO dim_region VALUES
    ('R-DEMO-N', '北京市', '华北', '中国'),
    ('R-DEMO-E', '上海市', '华东', '中国');
INSERT IGNORE INTO dim_customer VALUES
    ('C-DEMO-1', '模拟客户一', NULL, '普通'),
    ('C-DEMO-2', '模拟客户二', NULL, '普通');
INSERT IGNORE INTO dim_product VALUES
    ('P-DEMO-1', '模拟商品 A', '文具', '示例品牌'),
    ('P-DEMO-2', '模拟商品 B', '数码配件', '示例品牌');
INSERT IGNORE INTO dim_date VALUES
    (20260101, 2026, 'Q1', 1, 1),
    (20260102, 2026, 'Q1', 1, 2);
INSERT IGNORE INTO fact_order VALUES
    ('O-DEMO-1', 'C-DEMO-1', 'P-DEMO-1', 20260101, 'R-DEMO-N', 1, 120.00),
    ('O-DEMO-2', 'C-DEMO-2', 'P-DEMO-2', 20260102, 'R-DEMO-N', 1, 85.00),
    ('O-DEMO-3', 'C-DEMO-1', 'P-DEMO-2', 20260102, 'R-DEMO-E', 1, 99.00);
