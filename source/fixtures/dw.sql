CREATE DATABASE IF NOT EXISTS dw DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci;

USE dw;

CREATE TABLE IF NOT EXISTS dim_region
(
    region_id   VARCHAR(20) PRIMARY KEY,
    province    VARCHAR(50),
    region_name VARCHAR(50),
    country     VARCHAR(50)
);

CREATE TABLE IF NOT EXISTS dim_customer
(
    customer_id   VARCHAR(20) PRIMARY KEY,
    customer_name VARCHAR(50),
    gender        VARCHAR(10),
    member_level  VARCHAR(20)
);

CREATE TABLE IF NOT EXISTS dim_product
(
    product_id   VARCHAR(20) PRIMARY KEY,
    product_name VARCHAR(200),
    category     VARCHAR(50),
    brand        VARCHAR(50)
);

CREATE TABLE IF NOT EXISTS dim_date
(
    date_id INT PRIMARY KEY,
    year    INT,
    quarter VARCHAR(2),
    month   INT,
    day     INT
);

CREATE TABLE IF NOT EXISTS fact_order
(
    order_id       VARCHAR(30) PRIMARY KEY,
    customer_id    VARCHAR(20),
    product_id     VARCHAR(20),
    date_id        INT,
    region_id      VARCHAR(20),
    order_quantity INT,
    order_amount   FLOAT
);
