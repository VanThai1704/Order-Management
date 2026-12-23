# Copyright (c) 2026, Order Management Contributors
# For license information, please see license.txt

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

STATUS_NEW = "Mới"
STATUS_DELIVERED = "Đã giao"
STATUS_CANCELLED = "Hủy"

FINAL_STATUSES = {STATUS_DELIVERED, STATUS_CANCELLED}
ALLOWED_TRANSITIONS = {
	STATUS_NEW: {STATUS_NEW, STATUS_DELIVERED, STATUS_CANCELLED},
	STATUS_DELIVERED: set(),
	STATUS_CANCELLED: set(),
}


def _parse_positive_decimal(value, field_label):
	"""Parse value as a finite Decimal strictly greater than 0."""
	if value is None or value == "" or isinstance(value, bool):
		frappe.throw(
			_("{0} phải lớn hơn 0.").format(field_label),
			frappe.ValidationError,
		)

	try:
		decimal_value = Decimal(str(value).strip())
	except (InvalidOperation, ValueError):
		frappe.throw(
			_("{0} phải là một số hợp lệ.").format(field_label),
			frappe.ValidationError,
		)

	if not decimal_value.is_finite() or decimal_value <= 0:
		frappe.throw(
			_("{0} phải lớn hơn 0.").format(field_label),
			frappe.ValidationError,
		)

	return decimal_value


class CustomerOrder(Document):
	def validate(self):
		self._validate_status_transition()
		self._validate_required_text_fields()
		quantity, unit_price = self._validate_positive_numbers()
		self._calculate_total_amount(quantity, unit_price)

	def _validate_status_transition(self):
		if self.is_new():
			if not self.status:
				self.status = STATUS_NEW
			elif self.status != STATUS_NEW:
				frappe.throw(
					_("Đơn hàng mới tạo phải ở trạng thái '{0}'.").format(STATUS_NEW),
					frappe.ValidationError,
				)
			return

		# Lock row to read authoritative status and prevent concurrent state races.
		previous_status = frappe.db.get_value(
			self.doctype, self.name, "status", for_update=True
		)
		if previous_status is None:
			frappe.throw(
				_("Không tìm thấy đơn hàng '{0}' để kiểm tra trạng thái.").format(self.name),
				frappe.DoesNotExistError,
			)

		if previous_status in FINAL_STATUSES:
			frappe.throw(
				_(
					"Đơn hàng đã ở trạng thái '{0}', không thể chỉnh sửa hoặc đổi trạng thái."
				).format(previous_status),
				frappe.ValidationError,
			)

		allowed_next = ALLOWED_TRANSITIONS.get(previous_status, set())
		if self.status not in allowed_next:
			frappe.throw(
				_("Không thể chuyển trạng thái đơn hàng từ '{0}' sang '{1}'.").format(
					previous_status, self.status or ""
				),
				frappe.ValidationError,
			)

	def _validate_required_text_fields(self):
		self.customer = str(self.customer).strip() if self.customer is not None else ""
		self.item_name = str(self.item_name).strip() if self.item_name is not None else ""

		if not self.customer:
			frappe.throw(_("Khách hàng là bắt buộc."), frappe.ValidationError)

		if not self.item_name:
			frappe.throw(_("Mặt hàng là bắt buộc."), frappe.ValidationError)

	def _validate_positive_numbers(self):
		quantity = _parse_positive_decimal(self.quantity, _("Số lượng"))
		unit_price = _parse_positive_decimal(self.unit_price, _("Đơn giá"))
		return quantity, unit_price

	def _calculate_total_amount(self, quantity, unit_price):
		precision = self.precision("total_amount")
		if precision is None:
			precision = 2
		else:
			precision = int(precision)

		quantizer = Decimal(10) ** (-precision)
		total = (quantity * unit_price).quantize(quantizer, rounding=ROUND_HALF_UP)

		self.quantity = flt(float(quantity))
		self.unit_price = flt(float(unit_price))
		self.total_amount = flt(float(total), precision)
