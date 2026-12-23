// Copyright (c) 2026, Order Management Contributors
// For license information, please see license.txt

(() => {
	const STATUS_COLOR_MAP = {
		"Mới": "blue",
		"Đã giao": "green",
		"Hủy": "red",
	};

	frappe.listview_settings["Customer Order"] = {
		get_indicator(doc) {
			const color = STATUS_COLOR_MAP[doc.status] || "gray";
			return [__(doc.status), color, `status,=,${doc.status}`];
		},
	};
})();
