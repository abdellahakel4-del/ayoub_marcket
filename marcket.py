import customtkinter as ctk
from tkinter import messagebox, ttk, simpledialog
import json
import os

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class GroceryPOS_Categorized(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Grocery Pro POS - Category Edition")
        self.geometry("1450x900")
        
        self.db_file = "inventory_final.json"
        self.products = self.load_data()
        self.cart = [] 

        # --- Fonts (بناءً على طلبك السابق) ---
        self.header_font = ("Segoe UI", 28, "bold")
        self.main_font = ("Segoe UI", 22)
        self.btn_font = ("Segoe UI", 22, "bold")
        self.table_font = ("Arial", 18)  
        self.total_font = ("Segoe UI", 60, "bold")

        self.tabview = ctk.CTkTabview(self, segmented_button_selected_color="#1f538d")
        self.tabview.pack(fill="both", expand=True, padx=10, pady=10)
        self.tabview._segmented_button.configure(font=("Segoe UI", 24, "bold"))
        
        self.tab_sales = self.tabview.add("🛒 Sales Terminal")
        self.tab_inventory = self.tabview.add("📦 Storage Management")

        self.setup_sales_tab()
        self.setup_inventory_tab()

    def setup_sales_tab(self):
        self.tab_sales.grid_columnconfigure(0, weight=7)
        self.tab_sales.grid_columnconfigure(1, weight=3)
        self.tab_sales.grid_rowconfigure(0, weight=1)

        left_panel = ctk.CTkFrame(self.tab_sales, corner_radius=15)
        left_panel.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        
        ctk.CTkLabel(left_panel, text="FIND PRODUCT", font=self.header_font).pack(pady=10)
        
        self.sale_search = ctk.CTkEntry(left_panel, placeholder_text="Search name or category...", font=self.main_font, height=60)
        self.sale_search.pack(fill="x", padx=30, pady=10)
        self.sale_search.bind("<KeyRelease>", self.filter_sales)
        self.sale_search.bind("<Return>", lambda e: self.sale_qty.focus())

        # تم إضافة Category للجدول
        self.search_table = self.create_table(left_panel, ("Name", "Category", "Price", "Unit"))
        self.search_table.bind("<<TreeviewSelect>>", self.on_product_pick)

        bottom_action = ctk.CTkFrame(left_panel, fg_color="transparent")
        bottom_action.pack(fill="x", pady=20, padx=30)
        
        self.selection_text = ctk.CTkLabel(bottom_action, text="No Selection", font=self.main_font, text_color="yellow")
        self.selection_text.pack(side="left", padx=10)
        
        self.sale_qty = ctk.CTkEntry(bottom_action, placeholder_text="Qty", font=self.main_font, height=65, width=130, justify="center")
        self.sale_qty.pack(side="left", padx=10)
        self.sale_qty.bind("<Return>", lambda e: self.add_to_cart())

        ctk.CTkButton(bottom_action, text="ADD TO BILL", font=self.btn_font, height=75, fg_color="#28a745", command=self.add_to_cart).pack(side="right", fill="x", expand=True, padx=10)

        right_panel = ctk.CTkFrame(self.tab_sales, corner_radius=15, border_width=1)
        right_panel.grid(row=0, column=1, sticky="nsew", padx=10, pady=10)

        ctk.CTkLabel(right_panel, text="INVOICE", font=self.header_font).pack(pady=10)
        self.bill_table = self.create_table(right_panel, ("Item", "Qty", "Total"))
        self.bill_table.bind("<Double-1>", self.edit_cart_qty)
        self.bill_table.bind("<Delete>", self.delete_from_cart)

        self.total_display = ctk.CTkLabel(right_panel, text="$0.00", font=self.total_font, text_color="#28a745")
        self.total_display.pack(pady=20)
        
        ctk.CTkButton(right_panel, text="NEW SALE", font=self.btn_font, height=65, fg_color="#6c757d", command=self.clear_cart).pack(fill="x", padx=40, pady=10)

    def setup_inventory_tab(self):
        input_card = ctk.CTkFrame(self.tab_inventory, corner_radius=15)
        input_card.pack(pady=20, padx=20, fill="x")
        
        # خانات الإدخال
        self.inv_name = self.create_input(input_card, "Name", 0, 0)
        
        # خانة التصنيف الجديدة
        ctk.CTkLabel(input_card, text="Category", font=self.main_font).grid(row=0, column=1, pady=5)
        self.inv_cat = ctk.CTkComboBox(input_card, values=["General", "Food", "Drinks", "Cleaning", "Vegetables"], font=self.main_font, height=65, width=250)
        self.inv_cat.grid(row=1, column=1, padx=15, pady=10)

        self.inv_buy = self.create_input(input_card, "Cost", 0, 2)
        self.inv_sell = self.create_input(input_card, "Price", 0, 3)
        
        ctk.CTkLabel(input_card, text="Unit Type", font=self.main_font).grid(row=0, column=4, pady=5)
        self.inv_type = ctk.CTkComboBox(input_card, values=["Piece", "Kg"], font=self.main_font, height=65, width=180)
        self.inv_type.grid(row=1, column=4, padx=15, pady=10)

        # ربط الـ Enter
        self.inv_name.bind("<Return>", lambda e: self.inv_cat.focus())
        self.inv_buy.bind("<Return>", lambda e: self.inv_sell.focus())
        self.inv_sell.bind("<Return>", lambda e: self.add_product())

        btn_row = ctk.CTkFrame(self.tab_inventory, fg_color="transparent")
        btn_row.pack(pady=10)
        ctk.CTkButton(btn_row, text="Save Product", font=self.btn_font, height=75, width=320, command=self.add_product).grid(row=0, column=0, padx=20)
        ctk.CTkButton(btn_row, text="Delete Product", font=self.btn_font, height=75, width=320, fg_color="#dc3545", command=self.delete_product).grid(row=0, column=1, padx=20)

        self.inv_table = self.create_table(self.tab_inventory, ("Name", "Category", "Type", "Cost", "Price"))
        self.inv_table.bind("<Double-1>", self.edit_stock)
        self.update_inv_display()

    # --- CORE LOGIC ---
    def filter_sales(self, event=None):
        query = self.sale_search.get().lower()
        for i in self.search_table.get_children(): self.search_table.delete(i)
        for name, info in self.products.items():
            cat = info.get('category', 'General').lower()
            if query in name.lower() or query in cat:
                self.search_table.insert("", "end", values=(name, info.get('category', 'General'), f"${info['sell']:.2f}", info['type']))

    def on_product_pick(self, event):
        selected = self.search_table.selection()
        if selected:
            name = self.search_table.item(selected[0])['values'][0]
            self.selection_text.configure(text=f"Selected: {name}")
            self.sale_qty.delete(0, 'end')
            self.sale_qty.insert(0, "1") # القيمة الافتراضية 1 كما طلبت
            self.sale_qty.focus()

    def add_to_cart(self):
        selected = self.search_table.selection()
        if not selected: return
        name = self.search_table.item(selected[0])['values'][0]
        try:
            qty = float(self.sale_qty.get())
            price = self.products[name]['sell']
            self.cart.append([name, qty, price, qty * price])
            self.update_bill_display()
            self.sale_qty.delete(0, 'end')
            self.search_table.selection_remove(selected[0])
            self.selection_text.configure(text="No Selection")
            self.sale_search.delete(0, 'end')
            self.sale_search.focus()
        except: messagebox.showerror("Error", "Check Quantity!")

    def add_product(self):
        n = self.inv_name.get().strip().title()
        if not n: return
        try:
            self.products[n] = {
                "category": self.inv_cat.get(),
                "buy": float(self.inv_buy.get()), 
                "sell": float(self.inv_sell.get()), 
                "type": self.inv_type.get()
            }
            self.save_data(); self.update_inv_display()
            self.inv_name.delete(0, 'end'); self.inv_buy.delete(0, 'end'); self.inv_sell.delete(0, 'end')
            self.inv_name.focus()
        except: messagebox.showerror("Error", "Check prices")

    def edit_stock(self, event):
        selected = self.inv_table.selection()
        if not selected: return
        old_name = self.inv_table.item(selected[0])['values'][0]
        new_name = simpledialog.askstring("Edit", "New Name:", initialvalue=old_name)
        if not new_name: return
        new_buy = simpledialog.askfloat("Edit", "Cost:", initialvalue=self.products[old_name]['buy'])
        new_sell = simpledialog.askfloat("Edit", "Price:", initialvalue=self.products[old_name]['sell'])
        if new_buy is not None and new_sell is not None:
            cat = self.products[old_name].get('category', 'General')
            if new_name != old_name: del self.products[old_name]
            self.products[new_name] = {"category": cat, "buy": new_buy, "sell": new_sell, "type": "Piece"}
            self.save_data(); self.update_inv_display()

    # --- بقية الدوال المساعدة ---
    def delete_from_cart(self, event=None):
        selected = self.bill_table.selection()
        if selected:
            idx = self.bill_table.index(selected[0]); self.cart.pop(idx); self.update_bill_display()

    def update_bill_display(self):
        for i in self.bill_table.get_children(): self.bill_table.delete(i)
        total = sum(item[3] for item in self.cart)
        for item in self.cart: self.bill_table.insert("", "end", values=(item[0], item[1], f"${item[3]:.2f}"))
        self.total_display.configure(text=f"${total:,.2f}")

    def edit_cart_qty(self, event):
        selected = self.bill_table.selection()
        if not selected: return
        idx = self.bill_table.index(selected[0])
        new_q = simpledialog.askfloat("Edit", "Update Qty:", initialvalue=self.cart[idx][1])
        if new_q is not None:
            if new_q <= 0: self.cart.pop(idx)
            else: self.cart[idx][1] = new_q; self.cart[idx][3] = new_q * self.cart[idx][2]
            self.update_bill_display()

    def create_table(self, parent, cols):
        style = ttk.Style()
        style.configure("Treeview", rowheight=50, font=self.table_font)
        style.configure("Treeview.Heading", font=("Segoe UI", 20, "bold"))
        f = ctk.CTkFrame(parent); f.pack(fill="both", expand=True, padx=10, pady=10)
        t = ttk.Treeview(f, columns=cols, show='headings')
        for c in cols: t.heading(c, text=c.upper()); t.column(c, anchor="center")
        t.pack(fill="both", expand=True); return t

    def create_input(self, parent, label, row, col):
        ctk.CTkLabel(parent, text=label, font=self.main_font).grid(row=row, column=col, pady=5)
        e = ctk.CTkEntry(parent, font=self.main_font, height=65, width=250, justify="center")
        e.grid(row=row+1, column=col, padx=15, pady=10); return e

    def load_data(self):
        if os.path.exists(self.db_file):
            with open(self.db_file, "r") as f: return json.load(f)
        return {}

    def save_data(self):
        with open(self.db_file, "w") as f: json.dump(self.products, f)
        self.filter_sales()

    def delete_product(self):
        s = self.inv_table.selection()
        if s:
            n = self.inv_table.item(s[0])['values'][0]
            if messagebox.askyesno("Delete", f"Remove {n}?"):
                del self.products[n]; self.save_data(); self.update_inv_display()

    def update_inv_display(self):
        for i in self.inv_table.get_children(): self.inv_table.delete(i)
        for k, v in self.products.items():
            self.inv_table.insert("", "end", values=(k, v.get('category', 'General'), v['type'], v['buy'], v['sell']))

    def clear_cart(self):
        self.cart = []; self.update_bill_display()

if __name__ == "__main__":
    app = GroceryPOS_Categorized()
    app.mainloop()