-- SQL*Loader Control File Example for data/clean/customers.csv
-- Run via: sqlldr userid=user/pass@db control=load_customers.ctl log=load_customers.log
OPTIONS (SKIP=1)
LOAD DATA
INFILE '../../data/clean/customers.csv'
INTO TABLE dim_customer
APPEND
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    customer_id,
    customer_name,
    segment,
    region,
    city,
    signup_date DATE "YYYY-MM-DD"
)
