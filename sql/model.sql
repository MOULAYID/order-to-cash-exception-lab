-- Snapshot facts: independently aggregate each child table before joins.
CREATE OR REPLACE VIEW line_delivery AS
SELECT l.line_id,l.order_id,l.product_id,l.quantity,
  l.quantity*round(l.unit_price*(1-l.discount),2) AS order_value,
  l.quantity*l.unit_cost AS cost,
  coalesce(sum(s.quantity) FILTER (WHERE s.shipped_date <= DATE '2026-09-30'),0) AS shipped_qty,
  coalesce(sum(s.quantity) FILTER (WHERE s.delivered_date <= DATE '2026-09-30'),0) AS delivered_qty,
  coalesce(sum(s.quantity) FILTER (WHERE s.delivered_date <= o.promised_date AND s.delivered_date <= DATE '2026-09-30'),0) AS ontime_qty,
  max(s.delivered_date) FILTER (WHERE s.delivered_date <= DATE '2026-09-30') AS last_delivery,
  min(s.shipped_date) AS first_ship
FROM order_lines l JOIN orders o USING(order_id) LEFT JOIN shipments s USING(line_id)
GROUP BY l.line_id,l.order_id,l.product_id,l.quantity,l.unit_price,l.discount,l.unit_cost;

CREATE OR REPLACE VIEW invoice_base AS
WITH billed AS (SELECT i.invoice_id,i.order_id,i.invoice_date,i.due_date,i.duplicate_of AS source_duplicate_of,
 string_agg(il.line_id||':'||il.quantity||':'||il.unit_price, '|' ORDER BY il.line_id,il.quantity,il.unit_price) AS line_signature,
 coalesce(sum(il.quantity*il.unit_price),0) AS gross,
 coalesce(bool_or(il.unit_price <> round(ol.unit_price*(1-ol.discount),2)),false) AS price_mismatch,
 coalesce(bool_or(il.quantity <> ol.quantity),false) AS qty_mismatch
FROM invoices i LEFT JOIN invoice_lines il USING(invoice_id) LEFT JOIN order_lines ol USING(line_id)
WHERE i.invoice_date <= DATE '2026-09-30'
GROUP BY i.invoice_id,i.order_id,i.invoice_date,i.due_date,i.duplicate_of),
 matched AS (SELECT *,min(invoice_id) OVER(PARTITION BY order_id,invoice_date,due_date,line_signature) AS canonical_id FROM billed)
SELECT * EXCLUDE(line_signature,canonical_id),CASE WHEN invoice_id<>canonical_id AND line_signature IS NOT NULL THEN canonical_id END AS duplicate_of FROM matched;

CREATE OR REPLACE VIEW invoice_fact AS
WITH c AS (SELECT invoice_id,sum(amount) AS credited FROM credits WHERE credit_date<=DATE '2026-09-30' GROUP BY invoice_id),
 p AS (SELECT a.invoice_id,sum(a.amount) AS paid,max(p.payment_date) AS last_payment FROM allocations a JOIN payments p USING(payment_id) WHERE p.payment_date<=DATE '2026-09-30' GROUP BY a.invoice_id),
 d AS (SELECT invoice_id,count(*) AS disputes,count(*) FILTER(WHERE resolved_date IS NULL OR resolved_date>DATE '2026-09-30') AS open_disputes,
 sum(date_diff('day',opened_date,resolved_date)) FILTER(WHERE resolved_date<=DATE '2026-09-30') AS resolution_days,
 count(*) FILTER(WHERE resolved_date<=DATE '2026-09-30') AS resolved_count
 FROM disputes WHERE opened_date<=DATE '2026-09-30' GROUP BY invoice_id)
SELECT b.*, coalesce(c.credited,0) AS credits, gross-coalesce(c.credited,0) AS net_sales,
 coalesce(p.paid,0) AS paid, greatest(gross-coalesce(c.credited,0)-coalesce(p.paid,0),0) AS outstanding,
 p.last_payment, coalesce(d.disputes,0) AS disputes,coalesce(d.open_disputes,0) AS open_disputes,
 coalesce(d.resolution_days,0) AS resolution_days,coalesce(d.resolved_count,0) AS resolved_count,
 (price_mismatch OR qty_mismatch) AS wrong,
 CASE WHEN due_date>=DATE '2026-09-30' THEN 'Current'
 WHEN date_diff('day',due_date,DATE '2026-09-30')<=30 THEN '1–30'
 WHEN date_diff('day',due_date,DATE '2026-09-30')<=60 THEN '31–60'
 WHEN date_diff('day',due_date,DATE '2026-09-30')<=90 THEN '61–90' ELSE '90+' END AS aging_bucket
FROM invoice_base b LEFT JOIN c USING(invoice_id) LEFT JOIN p USING(invoice_id) LEFT JOIN d USING(invoice_id);

CREATE OR REPLACE VIEW order_fact AS
WITH l AS (SELECT order_id,sum(quantity) AS units,sum(least(delivered_qty,quantity)) AS delivered_units,
 sum(least(ontime_qty,quantity)) AS ontime_units,sum(shipped_qty) AS shipped_units,
 bool_and(delivered_qty>=quantity) AS full_delivery,bool_and(ontime_qty>=quantity) AS otif,
 max(last_delivery) AS last_delivery,min(first_ship) AS first_ship,sum(order_value) AS order_value,sum(order_value*(quantity-least(delivered_qty,quantity))/quantity) AS remaining_value,sum(cost) AS planned_cost,
 sum(least(delivered_qty,quantity)*cost/quantity) AS delivered_cost
 FROM line_delivery GROUP BY order_id),
 i AS (SELECT order_id,count(*) FILTER(WHERE duplicate_of IS NULL) AS invoice_count,
 count(*) FILTER(WHERE duplicate_of IS NOT NULL) AS duplicate_count,
 count(*) FILTER(WHERE duplicate_of IS NULL AND wrong) AS wrong_count,
 count(*) FILTER(WHERE duplicate_of IS NULL AND price_mismatch) AS price_count,
 count(*) FILTER(WHERE duplicate_of IS NULL AND qty_mismatch) AS qty_count,
 coalesce(sum(net_sales) FILTER(WHERE duplicate_of IS NULL),0) AS revenue,
 coalesce(sum(outstanding) FILTER(WHERE duplicate_of IS NULL),0) AS outstanding,
 coalesce(sum(outstanding) FILTER(WHERE duplicate_of IS NULL AND due_date<DATE '2026-09-30'),0) AS overdue,
 coalesce(sum(gross) FILTER(WHERE duplicate_of IS NOT NULL),0) AS duplicate_exposure,
 count(*) FILTER(WHERE duplicate_of IS NULL AND paid>0 AND outstanding>0) AS partial_payments,
 count(*) FILTER(WHERE duplicate_of IS NULL AND outstanding>0 AND due_date<DATE '2026-09-30') AS overdue_invoices,
 max(last_payment) FILTER(WHERE duplicate_of IS NULL) AS last_payment,
 min(due_date) FILTER(WHERE duplicate_of IS NULL AND outstanding>0 AND due_date<DATE '2026-09-30') AS oldest_overdue_due,
 min(invoice_date) FILTER(WHERE duplicate_of IS NULL) AS first_invoice,
 coalesce(sum(open_disputes) FILTER(WHERE duplicate_of IS NULL),0) AS open_disputes,
 coalesce(sum(disputes) FILTER(WHERE duplicate_of IS NULL),0) AS disputes,
 coalesce(sum(resolution_days) FILTER(WHERE duplicate_of IS NULL),0) AS resolution_days,
 coalesce(sum(resolved_count) FILTER(WHERE duplicate_of IS NULL),0) AS resolved_count
 FROM invoice_fact GROUP BY order_id),
 e AS (SELECT order_id,count(*) FILTER(WHERE event_type='stockout' AND event_date<=DATE '2026-09-30') AS stockout_count FROM events GROUP BY order_id)
SELECT o.*,c.name AS customer,w.name AS warehouse,l.* EXCLUDE(order_id),
 coalesce(i.invoice_count,0) AS invoice_count,coalesce(i.duplicate_count,0) AS duplicate_count,
 coalesce(i.wrong_count,0) AS wrong_count,coalesce(i.price_count,0) AS price_count,coalesce(i.qty_count,0) AS qty_count,
 coalesce(i.revenue,0) AS revenue,coalesce(i.outstanding,0) AS outstanding,coalesce(i.overdue,0) AS overdue,
 coalesce(i.duplicate_exposure,0) AS duplicate_exposure,coalesce(i.partial_payments,0) AS partial_payments,
 coalesce(i.overdue_invoices,0) AS overdue_invoices,i.last_payment,i.first_invoice,i.oldest_overdue_due,
 coalesce(i.open_disputes,0) AS open_disputes,coalesce(i.disputes,0) AS disputes,
 coalesce(i.resolution_days,0) AS resolution_days,coalesce(i.resolved_count,0) AS resolved_count,
 coalesce(e.stockout_count,0) AS stockout_count,
 CASE WHEN status<>'cancelled' AND promised_date<=DATE '2026-09-30' THEN true ELSE false END AS matured,
 CASE WHEN full_delivery THEN date_diff('day',order_date,last_delivery) END AS delivery_days,
 CASE WHEN i.invoice_count>0 AND i.outstanding=0 AND i.last_payment IS NOT NULL THEN date_diff('day',order_date,i.last_payment) END AS cash_days,
 CASE WHEN status<>'cancelled' AND NOT full_delivery THEN remaining_value ELSE 0 END AS unfulfilled_value,
 CASE WHEN status<>'cancelled' AND NOT full_delivery THEN date_diff('day',order_date,DATE '2026-09-30') END AS backlog_days
FROM orders o JOIN l USING(order_id) JOIN customers c USING(customer_id) JOIN warehouses w USING(warehouse_id)
LEFT JOIN i USING(order_id) LEFT JOIN e USING(order_id)
WHERE o.order_date<=DATE '2026-09-30';

CREATE OR REPLACE VIEW exceptions AS
WITH flags AS (
 SELECT order_id,'Cancellation' AS type,'Medium' AS severity,'Order desk' AS owner,'Confirm cancellation and release stock' AS action,15 AS cost,order_value AS impact,order_date AS opened FROM order_fact WHERE status='cancelled'
 UNION ALL SELECT order_id,'Stockout','High','Inventory','Validate availability; replenish or offer substitute',55,unfulfilled_value,order_date+1 FROM order_fact WHERE stockout_count>0
 UNION ALL SELECT order_id,'Delivery shortfall','High','Logistics',CASE WHEN shipped_units=0 THEN 'Investigate missing shipment' WHEN delivered_units=0 THEN 'Confirm carrier delivery status' ELSE 'Complete remaining partial shipment' END,70,unfulfilled_value,promised_date FROM order_fact WHERE matured AND NOT full_delivery
 UNION ALL SELECT order_id,'Late delivery','Medium','Logistics','Review carrier and dispatch milestone',35,order_value,promised_date FROM order_fact WHERE matured AND full_delivery AND NOT otif
 UNION ALL SELECT order_id,'Price mismatch','High','Billing','Compare invoice price with agreed net price',45,revenue,first_invoice FROM order_fact WHERE price_count>0
 UNION ALL SELECT order_id,'Quantity mismatch','High','Billing','Reconcile billed and ordered quantities',45,revenue,first_invoice FROM order_fact WHERE qty_count>0
 UNION ALL SELECT order_id,'Duplicate invoice','Critical','Billing','Block duplicate; verify credit or void',80,duplicate_exposure,first_invoice FROM order_fact WHERE duplicate_count>0
 UNION ALL SELECT order_id,'Partial payment','Medium','Credit control','Reconcile remittance and contact account owner',25,outstanding,last_payment FROM order_fact WHERE partial_payments>0
 UNION ALL SELECT order_id,'Overdue invoice','High','Credit control','Review aging, dispute and collection priority',40,overdue,oldest_overdue_due+1 FROM order_fact WHERE overdue_invoices>0
)
SELECT f.order_id||':'||type AS exception_id,f.*,date_diff('day',opened,DATE '2026-09-30') AS age,
 o.customer_id,o.customer,o.warehouse_id,o.warehouse, o.order_date
FROM flags f JOIN order_fact o USING(order_id);

CREATE OR REPLACE VIEW exception_summary AS
SELECT type,count(*) AS cases,sum(cost) AS estimated_cost,sum(impact) AS exposure FROM exceptions GROUP BY type;
