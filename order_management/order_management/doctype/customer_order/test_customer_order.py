# Copyright (c) 2026, Order Management Contributors
# For license information, please see license.txt

import frappe
from frappe.tests.utils import FrappeTestCase

from order_management.order_management.doctype.customer_order.customer_order import (
	STATUS_CANCELLED,
	STATUS_DELIVERED,
	STATUS_NEW,
)


def make_order(**kwargs):
	data = {
		"doctype": "Customer Order",
		"customer": "Nguyễn Văn A",
		"item_name": "Bàn phím cơ",
		"quantity": 2,
		"unit_price": 500000,
	}
	data.update(kwargs)
	return frappe.get_doc(data)


class TestCustomerOrder(FrappeTestCase):
	def test_create_order_defaults_to_new_and_calculates_total(self):
		doc = make_order(quantity=3, unit_price=150000).insert()

		self.assertEqual(doc.status, STATUS_NEW)
		self.assertEqual(doc.total_amount, 450000)

	def test_server_recalculates_tampered_total_amount(self):
		doc = make_order(quantity=4, unit_price=25000, total_amount=1).insert()

		self.assertEqual(doc.total_amount, 100000)

	def test_decimal_calculation_avoids_floating_point_error(self):
		doc = make_order(quantity=0.1, unit_price=3).insert()

		self.assertEqual(doc.total_amount, 0.3)

	def test_reject_non_positive_quantity(self):
		for invalid_qty in (0, -1, -0.01, None):
			doc = make_order(quantity=invalid_qty)
			with self.assertRaises(frappe.ValidationError):
				doc.insert()

	def test_reject_non_positive_unit_price(self):
		for invalid_price in (0, -100, -0.5, None):
			doc = make_order(unit_price=invalid_price)
			with self.assertRaises(frappe.ValidationError):
				doc.insert()

	def test_reject_blank_customer_or_item(self):
		with self.assertRaises(frappe.ValidationError):
			make_order(customer="   ").insert()

		with self.assertRaises(frappe.ValidationError):
			make_order(item_name="   ").insert()

	def test_reject_invalid_initial_status(self):
		for invalid_status in (STATUS_DELIVERED, STATUS_CANCELLED, "Đang giao"):
			doc = make_order(status=invalid_status)
			with self.assertRaises(frappe.ValidationError):
				doc.insert()

	def test_can_edit_order_while_new(self):
		doc = make_order(quantity=2, unit_price=100000).insert()

		doc.customer = "Trần Thị B"
		doc.quantity = 5
		doc.total_amount = 999
		doc.save()

		doc.reload()
		self.assertEqual(doc.customer, "Trần Thị B")
		self.assertEqual(doc.quantity, 5)
		self.assertEqual(doc.total_amount, 500000)
		self.assertEqual(doc.status, STATUS_NEW)

	def test_transition_new_to_delivered_and_lock(self):
		doc = make_order(quantity=2, unit_price=200000).insert()
		doc.status = STATUS_DELIVERED
		doc.save()

		doc.reload()
		self.assertEqual(doc.status, STATUS_DELIVERED)
		self.assertEqual(doc.total_amount, 400000)

		# Không thể sửa thông tin sau khi Đã giao
		doc.customer = "Khách hàng khác"
		with self.assertRaises(frappe.ValidationError):
			doc.save()

		# Không thể đổi trạng thái sang Mới hoặc Hủy
		doc.reload()
		doc.status = STATUS_NEW
		with self.assertRaises(frappe.ValidationError):
			doc.save()

		doc.reload()
		doc.status = STATUS_CANCELLED
		with self.assertRaises(frappe.ValidationError):
			doc.save()

	def test_transition_new_to_cancelled_and_lock(self):
		doc = make_order(quantity=1, unit_price=300000).insert()
		doc.status = STATUS_CANCELLED
		doc.save()

		doc.reload()
		self.assertEqual(doc.status, STATUS_CANCELLED)

		# Không thể sửa thông tin sau khi Hủy
		doc.item_name = "Chuột không dây"
		with self.assertRaises(frappe.ValidationError):
			doc.save()

		# Không thể đổi trạng thái sang Mới hoặc Đã giao
		doc.reload()
		doc.status = STATUS_NEW
		with self.assertRaises(frappe.ValidationError):
			doc.save()

		doc.reload()
		doc.status = STATUS_DELIVERED
		with self.assertRaises(frappe.ValidationError):
			doc.save()

	def test_reject_invalid_status_transition_from_new(self):
		doc = make_order().insert()

		for invalid_status in ("Đang giao", ""):
			doc.status = invalid_status
			with self.assertRaises(frappe.ValidationError):
				doc.save()
			doc.reload()
