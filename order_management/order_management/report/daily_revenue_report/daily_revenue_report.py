# Copyright (c) 2026, Order Management Contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils import add_days, flt, getdate

STATUS_DELIVERED = "Đã giao"


def execute(filters=None):
	filters = frappe._dict(filters or {})
	validate_filters(filters)

	columns = get_columns()
	data = get_data(filters)
	chart = get_chart_data(data)
	report_summary = get_report_summary(data)

	return columns, data, None, chart, report_summary


def validate_filters(filters):
	if filters.get("from_date") and filters.get("to_date"):
		if getdate(filters.from_date) > getdate(filters.to_date):
			frappe.throw(
				_("Từ ngày không được lớn hơn Đến ngày."),
				frappe.ValidationError,
			)


def get_columns():
	return [
		{
			"label": _("Ngày"),
			"fieldname": "order_date",
			"fieldtype": "Date",
			"width": 140,
		},
		{
			"label": _("Số đơn"),
			"fieldname": "order_count",
			"fieldtype": "Int",
			"width": 120,
		},
		{
			"label": _("Tổng thành tiền"),
			"fieldname": "total_revenue",
			"fieldtype": "Currency",
			"width": 180,
		},
	]


def get_data(filters):
	conditions = ["status = %(status)s"]
	values = {"status": STATUS_DELIVERED}

	if filters.get("from_date"):
		from_date = getdate(filters.from_date)
		conditions.append("creation >= %(from_datetime)s")
		values["from_datetime"] = f"{from_date} 00:00:00"

	if filters.get("to_date"):
		next_day = add_days(getdate(filters.to_date), 1)
		conditions.append("creation < %(to_datetime_exclusive)s")
		values["to_datetime_exclusive"] = f"{next_day} 00:00:00"

	where_clause = " AND ".join(conditions)

	query = f"""
		SELECT
			DATE(creation) AS order_date,
			COUNT(name) AS order_count,
			COALESCE(SUM(total_amount), 0) AS total_revenue
		FROM `tabCustomer Order`
		WHERE {where_clause}
		GROUP BY DATE(creation)
		ORDER BY DATE(creation) DESC
	"""

	rows = frappe.db.sql(query, values, as_dict=True)
	for row in rows:
		row["order_count"] = int(row.get("order_count") or 0)
		row["total_revenue"] = flt(row.get("total_revenue") or 0)

	return rows


def get_chart_data(data):
	if not data:
		return None

	chronological = list(reversed(data))
	return {
		"data": {
			"labels": [str(row["order_date"]) for row in chronological],
			"datasets": [
				{
					"name": _("Doanh thu"),
					"values": [row["total_revenue"] for row in chronological],
				}
			],
		},
		"type": "bar",
		"fieldtype": "Currency",
	}


def get_report_summary(data):
	total_orders = sum(row["order_count"] for row in data)
	total_revenue = flt(sum(row["total_revenue"] for row in data))
	return [
		{
			"value": total_orders,
			"indicator": "Blue",
			"label": _("Tổng số đơn đã giao"),
			"datatype": "Int",
		},
		{
			"value": total_revenue,
			"indicator": "Green",
			"label": _("Tổng doanh thu"),
			"datatype": "Currency",
		},
	]
