-- Clean raw invoice lines: trim, uppercase, strip punctuation and double spaces
DROP TABLE IF EXISTS invoices;
CREATE TABLE invoices AS
SELECT invoice_id,
       invoice_date,
       business_unit,
       supplier_name_raw,
       TRIM(REPLACE(REPLACE(REPLACE(REPLACE(UPPER(supplier_name_raw), '.', ''), ',', ''), '  ', ' '), '  ', ' ')) AS supplier_clean,
       TRIM(LOWER(REPLACE(REPLACE(description, ' - urgent', ''), ' per quote', ''))) AS description,
       NULLIF(TRIM(gl_category), '') AS gl_category,
       true_category,
       true_supplier,
       quantity,
       unit_price,
       amount_usd,
       NULLIF(TRIM(po_number), '') AS po_number
FROM invoices_raw
WHERE amount_usd > 0;
