# Copyright (c) 2026, Order Management Contributors
# For license information, please see license.txt

import frappe
from frappe.tests.utils import FrappeTestCase

from order_management.order_management.doctype.customer_order.customer_order import (
	STATUS_CANCELLED,
	STATUS_DELIVERED,
)
from order_management.order_management.report.daily_revenue_report.daily_revenue_report import (
	execute,
)


def create_order_at(created_at, status, quantity, unit_price, customer="Khách test"):
	doc = frappe.get_doc(
		{
			"doctype": "Customer Order",
			"customer": customer,
			"item_name": "Sản phẩm test",
			"quantity": quantity,
			"unit_price": unit_price,
		}
	).insert()

	if status in (STATUS_DELIVERED, STATUS_CANCELLED):
		doc.status = status
		doc.save()

	frappe.db.set_value(
		"Customer Order", doc.name, "creation", created_at, update_modified=False
	)
	return doc


class TestDailyRevenueReport(FrappeTestCase):
	def test_groups_delivered_orders_by_creation_date_only(self):
		# Ngày 2020-01-10: 2 đơn Đã giao (200k + 300k = 500k), 1 đơn Mới, 1 đơn Hủy
		create_order_at("2020-01-10 08:00:00", STATUS_DELIVERED, 2, 100000)
		create_order_at("2020-01-10 23:59:59", STATUS_DELIVERED, 3, 100000)
		create_order_at("2020-01-10 12:00:00", "Mới", 10, 100000)
		create_order_at("2020-01-10 15:00:00", STATUS_CANCELLED, 5, 100000)

		# Ngày 2020-01-11: 1 đơn Đã giao (150k)
		create_order_at("2020-01-11 09:30:00", STATUS_DELIVERED, 1, 150000)

		# Ngày 2020-01-12: ngoài khoảng filter
		create_order_at("2020-01-12 00:00:00", STATUS_DELIVERED, 1, 999999)

		columns, data, _, chart, summary = execute(
			{"from_date": "2020-01-10", "to_date": "2020-01-11"}
		)

		self.assertEqual(len(columns), 3)
		self.assertEqual(len(data), 2)

		# Sắp xếp giảm dần theo ngày
		self.assertEqual(str(data[0]["order_date"]), "2020-01-11")
		self.assertEqual(data[0]["order_count"], 1)
		self.assertEqual(data[0]["total_revenue"], 150000)

		self.assertEqual(str(data[1]["order_date"]), "2020-01-10")
		self.assertEqual(data[1]["order_count"], 2)
		self.assertEqual(data[1]["total_revenue"], 500000)

		self.assertIsNotNone(chart)
		self.assertEqual(summary[0]["value"], 3)
		self.assertEqual(summary[1]["value"], 650000)

	def test_empty_result_when_no_delivered_orders(self):
		create_order_at("2019-06-01 10:00:00", "Mới", 1, 50000)
		create_order_at("2019-06-01 11:00:00", STATUS_CANCELLED, 2, 50000)

		_, data, _, chart, summary = execute(
			{"from_date": "2019-06-01", "to_date": "2019-06-01"}
		)

		self.assertEqual(data, [])
		self.assertIsNone(chart)
		self.assertEqual(summary[0]["value"], 0)
		self.assertEqual(summary[1]["value"], 0)

	def test_reject_invalid_date_range(self):
		with self.assertRaises(frappe.ValidationError):
			execute({"from_date": "2020-01-15", "to_date": "2020-01-10"})
