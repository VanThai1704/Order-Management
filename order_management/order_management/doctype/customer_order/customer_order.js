// Copyright (c) 2026, Order Management Contributors
// For license information, please see license.txt

(() => {
	const FINAL_STATUSES = ["Đã giao", "Hủy"];

	function updateTotalPreview(frm) {
		// Chỉ dùng để xem trước trên giao diện; server luôn tự tính lại khi lưu.
		const qty = flt(frm.doc.quantity);
		const price = flt(frm.doc.unit_price);
		frm.set_value("total_amount", qty > 0 && price > 0 ? qty * price : 0);
	}

	frappe.ui.form.on("Customer Order", {
		refresh(frm) {
			const isFinal = !frm.is_new() && FINAL_STATUSES.includes(frm.doc.status);

			if (isFinal) {
				frm.set_read_only();
				frm.disable_save();
				return;
			}

			// Hiển thị nút chuyển trạng thái nhanh trên form Desk (server vẫn kiểm tra lại).
			if (!frm.is_new() && frm.doc.status === "Mới") {
				frm.add_custom_button(__("Đánh dấu Đã giao"), () => {
					frappe.confirm(
						__("Xác nhận chuyển đơn hàng sang 'Đã giao'? Sau đó sẽ không thể sửa."),
						() => {
							frm.set_value("status", "Đã giao").then(() => frm.save());
						}
					);
				});

				frm.add_custom_button(__("Hủy đơn"), () => {
					frappe.confirm(
						__("Xác nhận hủy đơn hàng? Sau đó sẽ không thể sửa."),
						() => {
							frm.set_value("status", "Hủy").then(() => frm.save());
						}
					);
				});
			}
		},

		quantity(frm) {
			updateTotalPreview(frm);
		},

		unit_price(frm) {
			updateTotalPreview(frm);
		},
	});
})();
