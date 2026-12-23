// Copyright (c) 2026, Order Management Contributors
// For license information, please see license.txt

frappe.query_reports["Daily Revenue Report"] = {
	filters: [
		{
			fieldname: "from_date",
			label: __("Từ ngày"),
			fieldtype: "Date",
		},
		{
			fieldname: "to_date",
			label: __("Đến ngày"),
			fieldtype: "Date",
		},
	],
};
