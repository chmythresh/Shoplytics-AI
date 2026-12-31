# Shoplytics-AI — Data Validation Report

## 1. Project Overview

**Project:** Shoplytics-AI  
**Dataset:** Brazilian E-Commerce Public Dataset by Olist  
**Database:** MySQL 8.0.46  
**Database Name:** `shoplytics_ai`

This report documents the database validation performed after importing the nine Olist CSV datasets into MySQL.

## 2. Dataset Import Summary

All nine CSV files were successfully imported.

| Table                | Imported Rows |
| -------------------- | ------------: |
| customers            |        99,441 |
| geolocation          |     1,000,163 |
| orders               |        99,441 |
| order_items          |       112,650 |
| payments             |       103,886 |
| reviews              |        99,224 |
| products             |        32,951 |
| sellers              |         3,095 |
| category_translation |            71 |
| **Total**            | **1,550,922** |

All imported row counts were independently verified against the original CSV files.

## 3. Database Integrity Validation

### 3.1 Foreign Key Validation

The following relationships were checked for orphan records.

| Relationship           | Orphan Records |
| ---------------------- | -------------: |
| Orders → Customers     |              0 |
| Order Items → Orders   |              0 |
| Order Items → Products |              0 |
| Order Items → Sellers  |              0 |
| Payments → Orders      |              0 |
| Reviews → Orders       |              0 |

**Result:** All tested foreign-key relationships passed.

### 3.2 Duplicate Record Validation

The following primary and composite keys were checked.

| Table                | Key                           | Duplicate Records |
| -------------------- | ----------------------------- | ----------------: |
| customers            | customer_id                   |                 0 |
| orders               | order_id                      |                 0 |
| products             | product_id                    |                 0 |
| sellers              | seller_id                     |                 0 |
| order_items          | order_id + order_item_id      |                 0 |
| payments             | order_id + payment_sequential |                 0 |
| reviews              | review_id + order_id          |                 0 |
| category_translation | product_category_name         |                 0 |

**Result:** All tested keys passed duplicate validation.

## 4. Missing Value Analysis

### 4.1 Orders

| Column                        | Missing Values |
| ----------------------------- | -------------: |
| order_approved_at             |            160 |
| order_delivered_carrier_date  |          1,783 |
| order_delivered_customer_date |          2,965 |

Missing timestamps were investigated by order status.

Some missing timestamps are expected for orders that have not reached the corresponding delivery stage. However, some delivered orders also contain missing timestamps and require special consideration in delivery analysis.

### 4.2 Products

| Column                     | Missing Values |
| -------------------------- | -------------: |
| product_category_name      |            610 |
| product_name_length        |            610 |
| product_description_length |            610 |
| product_photos_qty         |            610 |
| product_weight_g           |              2 |
| product_length_cm          |              2 |
| product_height_cm          |              2 |
| product_width_cm           |              2 |

### 4.3 Reviews

| Column                 | Missing Values |
| ---------------------- | -------------: |
| review_comment_title   |         87,658 |
| review_comment_message |         58,274 |

Review comments are optional fields and should not be treated as mandatory.

**Handling decision:** Missing values are preserved as SQL NULL. No original records were deleted or filled with invented values.

## 5. Timestamp Consistency Validation

The expected timestamp sequence is:

Purchase → Approval → Carrier Handover → Customer Delivery

The validation identified:

| Inconsistency                                   | Affected Orders |
| ----------------------------------------------- | --------------: |
| Approval before purchase                        |               0 |
| Carrier handover before approval                |           1,359 |
| Customer delivery before carrier handover       |              23 |
| **Total orders flagged by sequence validation** |       **1,382** |

Delivered orders with missing timestamps were also investigated. The query returned 23 affected delivered orders.

**Handling decision:**

- Preserve original timestamps.
- Do not manually change dates.
- Exclude incomplete or inconsistent timestamps from calculations that require valid chronology.
- Document these anomalies in delivery analysis.

## 6. Financial and Review Validation

| Validation                                      | Invalid Records |
| ----------------------------------------------- | --------------: |
| Negative product prices                         |               0 |
| Negative freight charges                        |               0 |
| Negative payment values                         |               0 |
| Payment installments less than or equal to zero |               2 |
| Review scores outside 1–5                       |               0 |

Two credit-card payment records were found with zero installments.

**Handling decision:** Preserve both records. Classify them as anomalies and exclude or separately classify them in installment-related analysis.

## 7. Product Measurement Validation

### 7.1 Negative Measurements

| Measurement | Negative Records |
| ----------- | ---------------: |
| Weight      |                0 |
| Length      |                0 |
| Height      |                0 |
| Width       |                0 |

### 7.2 Zero Weight

Four products were found with zero recorded weight.

All four belong to the `cama_mesa_banho` category.

**Handling decision:** Preserve the original values and exclude these records from calculations requiring a reliable product weight, or classify their weight as unknown.

## 8. Category Translation Validation

A total of 32,341 products have a category assigned.

Thirteen products belong to categories without an English translation.

| Original Category                             | Affected Products |
| --------------------------------------------- | ----------------: |
| pc_gamer                                      |                 3 |
| portateis_cozinha_e_preparadores_de_alimentos |                10 |
| **Total**                                     |            **13** |

There are also 610 products with missing category values.

**Handling decision:** Preserve original category names. Use English fallback labels in reporting when a translation is unavailable.

## 9. Identifier Validation

| Validation                                            | Invalid Records |
| ----------------------------------------------------- | --------------: |
| Order item IDs less than or equal to zero             |               0 |
| Payment sequential numbers less than or equal to zero |               0 |

**Result:** Both checks passed.

## 10. Data Quality Decisions

The following decisions were established during validation:

1. Preserve original dataset records.
2. Do not invent missing values.
3. Keep missing values as SQL NULL.
4. Do not modify inconsistent timestamps.
5. Identify invalid payment installment values separately.
6. Exclude zero-weight products from weight-dependent calculations.
7. Use fallback category labels for untranslated categories.
8. Document anomalies before performing analytical calculations.

## 11. Validation Conclusion

The nine Olist datasets were successfully imported into the `shoplytics_ai` MySQL database, with a total of 1,550,922 records.

The tested database relationships, primary keys, composite keys, financial values, product measurements, category translations and identifier rules were investigated.

Several data-quality anomalies were identified and documented. The original data was preserved without arbitrary modifications.

**Current milestone: Database Import and Data Validation**

**Next planned milestone:** Advanced SQL business queries and KPI development.

**Note:** SQL data validation is complete for the checks documented in this report. The overall SQL phase is not yet complete because advanced SQL queries and KPI development remain pending.

---

**Dataset Source:** Olist Brazilian E-Commerce Public Dataset  
https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce

**Dataset License:** CC BY-NC-SA 4.0
