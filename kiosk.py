import tkinter as tk
from tkinter import messagebox
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
import json, os, random, string, datetime
import customtkinter as ctk
import threading
from collections import Counter

# Set up the modern appearance for the UI
ctk.set_appearance_mode("Dark")  # Options: "Light", "Dark", "System"
ctk.set_default_color_theme("blue")  # Options: "blue", "green", "dark-blue"

# ---------------- File Paths ----------------
STAFF_FILE = "staff.json"
MENU_FILE = "menu.json"
ORDERS_FILE = "orders.json"
GIFTCARD_FILE = "giftcards.json"
CUSTOMERS_FILE = "customers.json"
AUDIT_FILE = "audit.json"

# ---------------- Load or Initialize Data ----------------
def load_data():
    global staff, menu, orders, giftcards, customers, audit_logs, total_sales
    staff = json.load(open(STAFF_FILE)) if os.path.exists(STAFF_FILE) else [
        {"username":"admin","password":"admin123","role":"Manager"},
        {"username":"cashier","password":"cash123","role":"Cashier"},
        {"username":"waiter","password":"waiter123","role":"Waiter"}
    ]
    menu = json.load(open(MENU_FILE)) if os.path.exists(MENU_FILE) else []
    orders = json.load(open(ORDERS_FILE)) if os.path.exists(ORDERS_FILE) else []
    giftcards = json.load(open(GIFTCARD_FILE)) if os.path.exists(GIFTCARD_FILE) else []
    customers = json.load(open(CUSTOMERS_FILE)) if os.path.exists(CUSTOMERS_FILE) else []
    audit_logs = json.load(open(AUDIT_FILE)) if os.path.exists(AUDIT_FILE) else []
    total_sales = sum(order["totalAmount"] for order in orders)

def save_data():
    json.dump(menu, open(MENU_FILE, "w"), indent=4)
    json.dump(orders, open(ORDERS_FILE, "w"), indent=4)
    json.dump(giftcards, open(GIFTCARD_FILE, "w"), indent=4)
    json.dump(customers, open(CUSTOMERS_FILE, "w"), indent=4)
    json.dump(audit_logs, open(AUDIT_FILE, "w"), indent=4)

def generate_code(length=8):
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=length))

def log_action(action):
    global audit_logs
    if App.current_user:
        audit_logs.append({"user": App.current_user["username"], "role": App.current_user["role"], "action": action, "time": str(datetime.datetime.now())})
        save_data()

current_order_items = []

# ---------------- Main Application Class ----------------
class App(ctk.CTk):
    current_user = None

    def __init__(self):
        super().__init__()
        self.title("Raycan Cafe POS")
        self.geometry("1000x700")
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.current_customer_phone = None
        self.customer_loyalty_points = 0

        self.login_frame = ctk.CTkFrame(self, corner_radius=10)
        self.main_frame = ctk.CTkFrame(self, corner_radius=10)
        self.kitchen_frame = ctk.CTkFrame(self, corner_radius=10)
        self.reports_frame = ctk.CTkFrame(self, corner_radius=10)

        self._build_login_ui()

    def _clear_frames(self):
        for frame in [self.login_frame, self.main_frame, self.kitchen_frame, self.reports_frame]:
            frame.grid_forget()

    def _build_login_ui(self):
        self._clear_frames()
        self.login_frame.grid(row=0, column=0, padx=20, pady=20, sticky="nsew")
        self.login_frame.grid_columnconfigure((0, 1), weight=1)
        self.login_frame.grid_rowconfigure((0, 1, 2, 3), weight=1)

        ctk.CTkLabel(self.login_frame, text="Raycan Cafe POS Login", font=ctk.CTkFont(size=24, weight="bold")).grid(row=0, column=0, columnspan=2, pady=(20, 40))
        
        ctk.CTkLabel(self.login_frame, text="Username:", anchor="e").grid(row=1, column=0, padx=20, pady=10, sticky="ew")
        self.entry_username = ctk.CTkEntry(self.login_frame)
        self.entry_username.grid(row=1, column=1, padx=20, pady=10, sticky="ew")

        ctk.CTkLabel(self.login_frame, text="Password:", anchor="e").grid(row=2, column=0, padx=20, pady=10, sticky="ew")
        self.entry_password = ctk.CTkEntry(self.login_frame, show="*")
        self.entry_password.grid(row=2, column=1, padx=20, pady=10, sticky="ew")

        self.button_login = ctk.CTkButton(self.login_frame, text="Login", command=self._perform_login, font=ctk.CTkFont(size=16, weight="bold"))
        self.button_login.grid(row=3, column=0, columnspan=2, padx=20, pady=20, sticky="ew")
        
        self.entry_password.bind("<Return>", lambda event: self._perform_login())

    def _perform_login(self):
        username = self.entry_username.get()
        password = self.entry_password.get()
        user = next((u for u in staff if u["username"] == username and u["password"] == password), None)
        
        if user:
            App.current_user = user
            log_action("Logged in")
            self._build_main_ui()
        else:
            messagebox.showerror("Login Failed", "Invalid username or password")

    def _build_main_ui(self):
        self._clear_frames()
        self.main_frame.grid(row=0, column=0, padx=20, pady=20, sticky="nsew")
        self.main_frame.grid_columnconfigure(0, weight=1)
        self.main_frame.grid_columnconfigure(1, weight=1)
        self.main_frame.grid_rowconfigure(2, weight=1)

        ctk.CTkLabel(self.main_frame, text="Raycan Cafe", font=ctk.CTkFont(size=24, weight="bold")).grid(row=0, column=0, columnspan=2, pady=10)
        self.user_label = ctk.CTkLabel(self.main_frame, text=f"Logged in as: {App.current_user['username']} ({App.current_user['role']})", font=ctk.CTkFont(size=14, weight="bold"))
        self.user_label.grid(row=0, column=1, padx=10, pady=10, sticky="ne")

        # Left Column for Order & Buttons
        left_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        left_frame.grid(row=1, column=0, padx=10, pady=10, sticky="nsew")
        left_frame.grid_columnconfigure(0, weight=1)
        left_frame.grid_rowconfigure(0, weight=1)

        ctk.CTkLabel(left_frame, text="Dish No:", anchor="e").grid(row=0, column=0, padx=10, pady=5, sticky="e")
        self.dish_entry = ctk.CTkEntry(left_frame, width=200)
        self.dish_entry.grid(row=0, column=1, padx=10, pady=5, sticky="w")
        
        self.dish_entry.bind("<Return>", lambda event: self.qty_entry.focus_set())

        ctk.CTkLabel(left_frame, text="Quantity:", anchor="e").grid(row=1, column=0, padx=10, pady=5, sticky="e")
        self.qty_entry = ctk.CTkEntry(left_frame, width=200)
        self.qty_entry.grid(row=1, column=1, padx=10, pady=5, sticky="w")
        
        self.qty_entry.bind("<Return>", self.add_item)

        button_frame = ctk.CTkFrame(left_frame, fg_color="transparent")
        button_frame.grid(row=2, column=0, columnspan=2, pady=20)
        button_frame.grid_columnconfigure(0, weight=1)

        ctk.CTkButton(button_frame, text="Add Item", command=self.add_item, font=ctk.CTkFont(size=16, weight="bold")).grid(row=0, column=0, padx=10, pady=5)
        ctk.CTkButton(button_frame, text="Start Order (Ctrl+S)", command=self.start_order, font=ctk.CTkFont(size=16, weight="bold")).grid(row=1, column=0, padx=10, pady=5)
        ctk.CTkButton(button_frame, text="Finalize Order (Ctrl+P)", command=self.finalize_order_dialog, font=ctk.CTkFont(size=16, weight="bold")).grid(row=2, column=0, padx=10, pady=5)
        ctk.CTkButton(button_frame, text="Show Shortcuts", command=self.show_shortcuts, font=ctk.CTkFont(size=16, weight="bold")).grid(row=3, column=0, padx=10, pady=5)
        
        manager_frame = ctk.CTkFrame(left_frame, fg_color="transparent")
        manager_frame.grid(row=3, column=0, columnspan=2, pady=20)
        manager_frame.grid_columnconfigure(0, weight=1)
        
        self.btn_add_dish = ctk.CTkButton(manager_frame, text="Add Dish", command=self.add_dish, font=ctk.CTkFont(size=16, weight="bold"))
        self.btn_add_dish.grid(row=0, column=0, padx=10, pady=5, sticky="ew")
        self.btn_update_dish = ctk.CTkButton(manager_frame, text="Update Dish", command=self.update_dish, font=ctk.CTkFont(size=16, weight="bold"))
        self.btn_update_dish.grid(row=1, column=0, padx=10, pady=5, sticky="ew")
        self.btn_delete_dish = ctk.CTkButton(manager_frame, text="Delete Dish", command=self.delete_dish, font=ctk.CTkFont(size=16, weight="bold"))
        self.btn_delete_dish.grid(row=2, column=0, padx=10, pady=5, sticky="ew")
        self.btn_create_giftcard = ctk.CTkButton(manager_frame, text="Create Gift Card", command=self.create_giftcard, font=ctk.CTkFont(size=16, weight="bold"))
        self.btn_create_giftcard.grid(row=3, column=0, padx=10, pady=5, sticky="ew")
        self.btn_reports = ctk.CTkButton(manager_frame, text="Reports & Analytics", command=self._show_reports_view, font=ctk.CTkFont(size=16, weight="bold"))
        self.btn_reports.grid(row=4, column=0, padx=10, pady=5, sticky="ew")
        self.btn_kitchen = ctk.CTkButton(manager_frame, text="Kitchen View", command=self._show_kitchen_view, font=ctk.CTkFont(size=16, weight="bold"))
        self.btn_kitchen.grid(row=5, column=0, padx=10, pady=5, sticky="ew")

        # Right Column for Menu Display
        menu_frame = ctk.CTkFrame(self.main_frame)
        menu_frame.grid(row=1, column=1, rowspan=2, padx=10, pady=10, sticky="nsew")
        menu_frame.grid_columnconfigure(0, weight=1)
        menu_frame.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(menu_frame, text="Menu & Inventory", font=ctk.CTkFont(size=18, weight="bold")).grid(row=0, column=0, padx=10, pady=10)
        
        self.menu_list_frame = ctk.CTkScrollableFrame(menu_frame, width=400)
        self.menu_list_frame.grid(row=1, column=0, padx=10, pady=10, sticky="nsew")
        self.menu_list_frame.grid_columnconfigure(0, weight=1)

        # Update button to refresh menu display
        ctk.CTkButton(menu_frame, text="Refresh Menu", command=self.update_menu_display).grid(row=2, column=0, pady=10)

        # Bindings
        self.bind('<Control-p>', self.finalize_order_dialog)
        self.bind('<Control-s>', self.start_order)

        if App.current_user["role"] != "Manager":
            self.btn_add_dish.configure(state="disabled")
            self.btn_update_dish.configure(state="disabled")
            self.btn_delete_dish.configure(state="disabled")
            self.btn_create_giftcard.configure(state="disabled")
            self.btn_reports.configure(state="disabled")

        if App.current_user["role"] not in ["Manager", "Waiter"]:
            self.btn_add_item.configure(state="disabled")
            self.btn_start_order.configure(state="disabled")

        if App.current_user["role"] not in ["Manager", "Waiter", "Cashier"]:
            self.btn_kitchen.configure(state="disabled")

        self.update_menu_display()

    def show_shortcuts(self):
        shortcuts_text = (
            "Keyboard Shortcuts:\n\n"
            "Press **Enter** after filling the Dish No. field to go to the Quantity field.\n"
            "Press **Enter** after filling the Quantity field to add the item to the order.\n"
            "Press **Ctrl + P** to finalize the current order.\n"
            "Press **Ctrl + S** to start a new order."
        )
        messagebox.showinfo("Keyboard Shortcuts", shortcuts_text)

    def update_menu_display(self):
        for widget in self.menu_list_frame.winfo_children():
            widget.destroy()

        if not menu:
            ctk.CTkLabel(self.menu_list_frame, text="No dishes available.").pack(padx=10, pady=10)
            return

        for i, m in enumerate(menu):
            low_stock_text = " (Low Stock!)" if m['stock'] <= 5 else ""
            dish_text = f"{i+1}. {m['name']} - Rs.{m['price']} | Stock: {m['stock']}{low_stock_text}"
            ctk.CTkLabel(self.menu_list_frame, text=dish_text, justify="left", wraplength=350, font=ctk.CTkFont(size=14)).pack(anchor="w", padx=10, pady=5)
            
    def _show_kitchen_view(self):
        self._clear_frames()
        self.kitchen_frame.grid(row=0, column=0, padx=20, pady=20, sticky="nsew")
        self.kitchen_frame.grid_columnconfigure(0, weight=1)
        
        ctk.CTkLabel(self.kitchen_frame, text="Kitchen Display", font=ctk.CTkFont(size=24, weight="bold")).grid(row=0, column=0, pady=10)
        self.kitchen_scroll_frame = ctk.CTkScrollableFrame(self.kitchen_frame, width=700, height=450, corner_radius=10)
        self.kitchen_scroll_frame.grid(row=1, column=0, pady=10, sticky="nsew")
        self.kitchen_scroll_frame.grid_columnconfigure(0, weight=1)

        ctk.CTkButton(self.kitchen_frame, text="Back to Main Menu", command=self._build_main_ui).grid(row=2, column=0, pady=10)
        
        self.update_kitchen_display()

    def update_kitchen_display(self):
        for widget in self.kitchen_scroll_frame.winfo_children():
            widget.destroy()

        pending_orders = [o for o in orders if o['status'] == 'Pending']
        if not pending_orders:
            ctk.CTkLabel(self.kitchen_scroll_frame, text="No pending orders.").grid(row=0, column=0, padx=10, pady=10)
            return

        for i, order in enumerate(pending_orders):
            order_frame = ctk.CTkFrame(self.kitchen_scroll_frame, corner_radius=10, fg_color=("gray80", "gray20"))
            order_frame.grid(row=i, column=0, padx=10, pady=10, sticky="ew")
            order_frame.grid_columnconfigure(0, weight=1)
            
            ctk.CTkLabel(order_frame, text=f"Order #{order['orderNo']} (Customer: {order['customer']})", font=ctk.CTkFont(size=18, weight="bold")).grid(row=0, column=0, padx=10, pady=5, sticky="w")
            
            items_text = "\n".join([f"   - {item['qty']} x {item['name']}" for item in order['items']])
            ctk.CTkLabel(order_frame, text="Items:\n" + items_text, justify="left", wraplength=400).grid(row=1, column=0, padx=20, pady=5, sticky="w")
            
            complete_btn = ctk.CTkButton(order_frame, text="Order Ready", command=lambda o=order: self.mark_order_complete(o))
            complete_btn.grid(row=2, column=0, padx=10, pady=10, sticky="e")
        
    def mark_order_complete(self, order):
        for o in orders:
            if o['orderNo'] == order['orderNo']:
                o['status'] = 'Completed'
                break
        save_data()
        log_action(f"Marked order {order['orderNo']} as complete")
        self.update_kitchen_display()

    def _show_reports_view(self):
        self._clear_frames()
        self.reports_frame.grid(row=0, column=0, padx=20, pady=20, sticky="nsew")
        self.reports_frame.grid_columnconfigure(0, weight=1)
        self.reports_frame.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(self.reports_frame, text="Sales Reports", font=ctk.CTkFont(size=24, weight="bold")).grid(row=0, column=0, columnspan=2, pady=(10, 20))

        ctk.CTkButton(self.reports_frame, text="Generate Daily Report", command=self.generate_daily_report).grid(row=1, column=0, padx=10, pady=5)
        ctk.CTkButton(self.reports_frame, text="Generate Weekly Report", command=self.generate_weekly_report).grid(row=1, column=1, padx=10, pady=5)
        ctk.CTkButton(self.reports_frame, text="Generate Monthly Report", command=self.generate_monthly_report).grid(row=2, column=0, padx=10, pady=5)
        ctk.CTkButton(self.reports_frame, text="View All Orders", command=self.view_all_orders).grid(row=2, column=1, padx=10, pady=5)
        ctk.CTkButton(self.reports_frame, text="Top 5 Best-Selling Items", command=self.generate_bestsellers_report).grid(row=3, column=0, columnspan=2, padx=10, pady=5)
        ctk.CTkButton(self.reports_frame, text="Back to Main Menu", command=self._build_main_ui).grid(row=4, column=0, columnspan=2, pady=20)
        
        self.report_label = ctk.CTkLabel(self.reports_frame, text="", font=ctk.CTkFont(size=14))
        self.report_label.grid(row=5, column=0, columnspan=2, padx=10, pady=10, sticky="nsew")

    def generate_daily_report(self):
        today = datetime.date.today()
        daily_orders = [o for o in orders if datetime.datetime.strptime(o['time'], '%Y-%m-%d %H:%M:%S.%f').date() == today]
        total_sales = sum(o['totalAmount'] for o in daily_orders)
        total_items = sum(item['qty'] for o in daily_orders for item in o['items'])
        report_text = f"--- Daily Sales Report ({today}) ---\n"
        report_text += f"Total Orders: {len(daily_orders)}\n"
        report_text += f"Total Items Sold: {total_items}\n"
        report_text += f"Total Revenue: Rs. {total_sales:.2f}"
        self.report_label.configure(text=report_text)

    def generate_weekly_report(self):
        today = datetime.date.today()
        start_of_week = today - datetime.timedelta(days=today.weekday())
        weekly_orders = [o for o in orders if start_of_week <= datetime.datetime.strptime(o['time'], '%Y-%m-%d %H:%M:%S.%f').date() <= today]
        total_sales = sum(o['totalAmount'] for o in weekly_orders)
        total_items = sum(item['qty'] for o in weekly_orders for item in o['items'])
        report_text = f"--- Weekly Sales Report (Week of {start_of_week}) ---\n"
        report_text += f"Total Orders: {len(weekly_orders)}\n"
        report_text += f"Total Items Sold: {total_items}\n"
        report_text += f"Total Revenue: Rs. {total_sales:.2f}"
        self.report_label.configure(text=report_text)

    def generate_monthly_report(self):
        today = datetime.date.today()
        monthly_orders = [o for o in orders if datetime.datetime.strptime(o['time'], '%Y-%m-%d %H:%M:%S.%f').date().month == today.month and datetime.datetime.strptime(o['time'], '%Y-%m-%d %H:%M:%S.%f').date().year == today.year]
        total_sales = sum(o['totalAmount'] for o in monthly_orders)
        total_items = sum(item['qty'] for o in monthly_orders for item in o['items'])
        report_text = f"--- Monthly Sales Report ({today.strftime('%B %Y')}) ---\n"
        report_text += f"Total Orders: {len(monthly_orders)}\n"
        report_text += f"Total Items Sold: {total_items}\n"
        report_text += f"Total Revenue: Rs. {total_sales:.2f}"
        self.report_label.configure(text=report_text)

    def generate_bestsellers_report(self):
        item_counts = Counter()
        for order in orders:
            for item in order['items']:
                item_counts[item['name']] += item['qty']

        bestsellers = item_counts.most_common(5)
        
        if not bestsellers:
            self.report_label.configure(text="No items have been sold yet.")
            return

        report_text = "--- Top 5 Best-Selling Items ---\n\n"
        for rank, (item_name, quantity) in enumerate(bestsellers, 1):
            report_text += f"{rank}. {item_name}: {quantity} units sold\n"
        self.report_label.configure(text=report_text)


    def view_all_orders(self):
        if not orders:
            self.report_label.configure(text="No orders have been placed yet.")
            return
        
        all_orders_text = "--- All Orders ---\n"
        for o in orders:
            all_orders_text += f"Order #{o['orderNo']} | Customer: {o['customer']} | Total: Rs. {o['totalAmount']:.2f} | Status: {o.get('status', 'N/A')}\n"
            all_orders_text += "Items:\n" + "\n".join([f"  - {item['qty']} x {item['name']}" for item in o['items']]) + "\n\n"
        self.report_label.configure(text=all_orders_text)

    # ---------------- Menu Management ----------------
    def add_dish(self):
        if App.current_user["role"] != "Manager": messagebox.showwarning("Permission Denied", "Only Manager can add dishes"); return
        name = ctk.CTkInputDialog(text="Dish Name:", title="Add Dish").get_input()
        if not name: return
        try:
            price_str = ctk.CTkInputDialog(text=f"Price for {name}:", title="Add Dish").get_input()
            if not price_str: return
            price = int(price_str)
            stock_str = ctk.CTkInputDialog(text=f"Stock quantity for {name}:", title="Add Dish").get_input()
            if not stock_str: return
            stock = int(stock_str)
        except (ValueError, TypeError):
            messagebox.showerror("Error", "Invalid input. Price and Stock must be numbers.")
            return
        menu.append({"name": name, "price": price, "stock": stock})
        save_data()
        messagebox.showinfo("Success", f"Dish '{name}' added")
        log_action(f"Added dish {name}")
        self.update_menu_display()

    def update_dish(self):
        if App.current_user["role"] != "Manager": messagebox.showwarning("Permission Denied", "Only Manager can update"); return
        if not menu: messagebox.showwarning("Menu Empty", "No dishes to update"); return
        names = [f"{i+1}. {m['name']}" for i, m in enumerate(menu)]
        try:
            choice_str = ctk.CTkInputDialog(text="Select dish number:\n" + "\n".join(names), title="Update Dish").get_input()
            if not choice_str: return
            choice = int(choice_str) - 1
            if not (0 <= choice < len(menu)): raise ValueError
            
            price_str = ctk.CTkInputDialog(text=f"Enter new price for {menu[choice]['name']}:", title="Update Dish").get_input()
            if not price_str: return
            price = int(price_str)
            
            stock_str = ctk.CTkInputDialog(text=f"Enter new stock for {menu[choice]['name']}:", title="Update Dish").get_input()
            if not stock_str: return
            stock = int(stock_str)
            
            menu[choice]["price"] = price
            menu[choice]["stock"] = stock
            save_data()
            messagebox.showinfo("Success", f"Dish '{menu[choice]['name']}' updated")
            log_action(f"Updated dish {menu[choice]['name']}")
            self.update_menu_display()
        except (ValueError, IndexError):
            messagebox.showerror("Error", "Invalid input. Please select a valid dish number and enter valid numbers.")

    def delete_dish(self):
        if App.current_user["role"] != "Manager": messagebox.showwarning("Permission Denied", "Only Manager can delete"); return
        if not menu: messagebox.showwarning("Menu Empty", "No dishes to delete"); return
        names = [f"{i+1}. {m['name']}" for i, m in enumerate(menu)]
        try:
            choice_str = ctk.CTkInputDialog(text="Select dish number:\n" + "\n".join(names), title="Delete Dish").get_input()
            if not choice_str: return
            choice = int(choice_str) - 1
            if messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete {menu[choice]['name']}?"):
                deleted = menu.pop(choice)
                save_data()
                messagebox.showinfo("Deleted", f"Dish {deleted['name']} deleted")
                log_action(f"Deleted dish {deleted['name']}")
                self.update_menu_display()
        except (ValueError, IndexError):
            messagebox.showerror("Error", "Invalid input. Please select a valid dish number.")

    def show_menu(self):
        # This function is no longer needed in the split-screen design but is kept for compatibility
        if not menu:
            messagebox.showinfo("Menu", "No dishes available.")
            return
        menu_text = "\n".join([f"{i+1}. {m['name']} - Rs.{m['price']} - Stock:{m['stock']}" for i, m in enumerate(menu)])
        messagebox.showinfo("Menu", menu_text)

    # ---------------- Gift Card ----------------
    def create_giftcard(self):
        if App.current_user["role"] != "Manager": messagebox.showwarning("Permission Denied", "Only Manager can create gift card"); return
        try:
            amt_str = ctk.CTkInputDialog(text="Enter amount for the gift card:", title="Create Gift Card").get_input()
            if not amt_str: return
            amt = int(amt_str)
            code = generate_code()
            giftcards.append({"code": code, "amount": amt, "status": "unused"})
            save_data()
            messagebox.showinfo("Gift Card Created", f"Gift Card Code: {code}\nAmount: Rs.{amt}")
            log_action(f"Created gift card with code {code}")
        except (ValueError, TypeError):
            messagebox.showerror("Error", "Invalid amount.")

    # ---------------- Loyalty ----------------
    def update_loyalty(self, customer_phone, total, points_redeemed):
        global customers
        if not customer_phone: return
        cust = next((c for c in customers if c["phone"] == customer_phone), None)
        points_earned = int(total // 100)
        
        if cust:
            cust["points"] += points_earned - points_redeemed
        else:
            customers.append({"phone": customer_phone, "points": points_earned})
        save_data()
        return points_earned

    # ---------------- Order Management ----------------
    def start_order(self, event=None):
        global current_order_items
        customer_phone = ctk.CTkInputDialog(text="Enter Customer's Phone Number:", title="Start Order").get_input()
        if not customer_phone: return
        self.current_customer_phone = customer_phone
        current_order_items.clear()
        
        cust = next((c for c in customers if c["phone"] == customer_phone), None)
        if cust:
            self.customer_loyalty_points = cust["points"]
            messagebox.showinfo("New Order", f"Order started for customer. Current loyalty points: {self.customer_loyalty_points}")
        else:
            self.customer_loyalty_points = 0
            messagebox.showinfo("New Order", f"New customer detected. Order started.")

        self.dish_entry.focus_set()
        log_action(f"Started new order for customer {customer_phone}")

    def add_item(self, event=None):
        if not self.current_customer_phone:
            messagebox.showwarning("Warning", "Please start an order first.")
            return
        try:
            dish_index = int(self.dish_entry.get()) - 1
            quantity = int(self.qty_entry.get())
            if not (0 <= dish_index < len(menu)) or quantity <= 0:
                raise ValueError
            if menu[dish_index]["stock"] < quantity:
                messagebox.showwarning("Stock Error", "Not enough stock for this dish.")
                return

            dish_name = menu[dish_index]["name"]
            dish_price = menu[dish_index]["price"]
            item_total = dish_price * quantity
            current_order_items.append({"name": dish_name, "price": dish_price, "qty": quantity, "total": item_total})

            self.dish_entry.delete(0, tk.END)
            self.qty_entry.delete(0, tk.END)
            self.dish_entry.focus_set()
            messagebox.showinfo("Item Added", f"{quantity} x {dish_name} added to the order.")
        except (ValueError, IndexError):
            messagebox.showerror("Error", "Invalid input. Please enter a valid dish number and quantity.")
            
    def finalize_order_dialog(self, event=None):
        if not self.current_customer_phone or not current_order_items:
            messagebox.showwarning("Warning", "No items to finalize.")
            return
        
        total = sum(i['total'] for i in current_order_items)
        
        dialog = ctk.CTkToplevel(self)
        dialog.geometry("450x450")
        dialog.title("Confirm Order")
        dialog.grab_set()

        ctk.CTkLabel(dialog, text="Order Summary", font=ctk.CTkFont(size=20, weight="bold")).pack(pady=10)
        
        summary_text = ""
        for item in current_order_items:
            summary_text += f"{item['qty']}x {item['name']} - Rs.{item['total']:.2f}\n"
        
        summary_text += f"\nSubtotal: Rs.{total:.2f}"
        
        ctk.CTkLabel(dialog, text=summary_text, justify="left").pack(padx=20, pady=10)
        
        def confirm_and_proceed():
            dialog.destroy()
            self.finalize_order()

        # Add loyalty point redemption option
        points_to_redeem = ctk.CTkEntry(dialog, placeholder_text="Redeem Loyalty Points...")
        if self.customer_loyalty_points > 0:
            points_to_redeem.pack(pady=10)
            ctk.CTkLabel(dialog, text=f"Available Points: {self.customer_loyalty_points}", font=ctk.CTkFont(size=12)).pack(pady=5)
            
        def on_confirm_with_points():
            try:
                redeemed_points = int(points_to_redeem.get() or 0)
                if redeemed_points > self.customer_loyalty_points:
                    messagebox.showerror("Error", "Not enough loyalty points to redeem.")
                    return
                dialog.destroy()
                self.finalize_order(points_redeemed=redeemed_points)
            except (ValueError, TypeError):
                messagebox.showerror("Error", "Invalid loyalty points entered.")
        
        if self.customer_loyalty_points > 0:
            ctk.CTkButton(dialog, text="Confirm & Redeem Points", command=on_confirm_with_points).pack(pady=10)
        
        ctk.CTkButton(dialog, text="Confirm & Proceed", command=confirm_and_proceed).pack(pady=10)
        ctk.CTkButton(dialog, text="Cancel", command=dialog.destroy).pack(pady=5)

    def generate_invoice(self, order):
        if not os.path.exists("invoices"):
            os.makedirs("invoices")
        pdf_file = os.path.join("invoices", f"Invoice_Order_{order['orderNo']}.pdf")
        c = canvas.Canvas(pdf_file, pagesize=A4)
        width, height = A4
        y_pos = height - 50

        # Header
        c.setFont("Helvetica-Bold", 24)
        c.drawCentredString(width / 2, y_pos, "Raycan Cafe")
        y_pos -= 25
        c.setFont("Helvetica-Oblique", 12)
        c.drawCentredString(width / 2, y_pos, "123 Food Street, City | Phone: 9876543210")
        y_pos -= 20
        c.line(50, y_pos, width - 50, y_pos)
        y_pos -= 30

        # Order info
        c.setFont("Helvetica-Bold", 14)
        c.drawString(50, y_pos, f"Invoice #: {order['orderNo']}")
        c.drawString(width / 2, y_pos, f"Date: {order['time'].split(' ')[0]}")
        y_pos -= 20
        c.drawString(50, y_pos, f"Customer Phone: {order['customer_phone']}")
        y_pos -= 30
        
        # Table header
        c.setFont("Helvetica-Bold", 12)
        c.drawString(50, y_pos, "Qty")
        c.drawString(100, y_pos, "Item Description")
        c.drawString(350, y_pos, "Unit Price")
        c.drawString(450, y_pos, "Total")
        y_pos -= 15
        c.line(50, y_pos, width - 50, y_pos)
        y_pos -= 20

        # Table content
        c.setFont("Helvetica", 12)
        for item in order["items"]:
            c.drawString(50, y_pos, str(item["qty"]))
            c.drawString(100, y_pos, item["name"])
            c.drawString(350, y_pos, f"Rs. {item['price']:.2f}")
            c.drawString(450, y_pos, f"Rs. {item['total']:.2f}")
            y_pos -= 20
        
        y_pos -= 20
        c.line(width - 200, y_pos, width - 50, y_pos)
        y_pos -= 15
        
        # Totals and details
        c.setFont("Helvetica-Bold", 12)
        c.drawString(width - 200, y_pos, "Subtotal:")
        c.drawString(width - 100, y_pos, f"Rs. {sum(i['total'] for i in order['items']):.2f}")
        y_pos -= 20
        
        if order.get("discountApplied", False):
            c.drawString(width - 200, y_pos, "Discount (10%):")
            c.drawString(width - 100, y_pos, f"-Rs. {sum(i['total'] for i in order['items']) * 0.1:.2f}")
            y_pos -= 20
        
        if order.get("giftUsed"):
            c.drawString(width - 200, y_pos, "Gift Card Used:")
            c.drawString(width - 100, y_pos, f"-Rs. {order.get('giftAmountUsed', 0):.2f}")
            y_pos -= 20

        if order.get("loyaltyDiscount"):
            c.drawString(width - 200, y_pos, f"Loyalty Discount:")
            c.drawString(width - 100, y_pos, f"-Rs. {order.get('loyaltyDiscount'):.2f}")
            y_pos -= 20
        
        c.drawString(width - 200, y_pos, "GST (5%):")
        subtotal_after_discounts = sum(i['total'] for i in order['items'])
        if order.get("discountApplied", False):
             subtotal_after_discounts *= 0.9
        if order.get("giftUsed"):
            subtotal_after_discounts -= order.get('giftAmountUsed', 0)
        if order.get("loyaltyDiscount"):
            subtotal_after_discounts -= order.get('loyaltyDiscount', 0)
        gst_amount = subtotal_after_discounts * 0.05
        c.drawString(width - 100, y_pos, f"Rs. {gst_amount:.2f}")
        y_pos -= 20
        
        c.setFont("Helvetica-Bold", 16)
        c.drawString(width - 200, y_pos, "TOTAL:")
        c.drawString(width - 100, y_pos, f"Rs. {order['totalAmount']:.2f}")
        y_pos -= 20
        
        loyalty_points = order.get("loyaltyPoints", 0)
        if loyalty_points > 0:
            c.setFont("Helvetica", 12)
            y_pos -= 20
            c.drawCentredString(width / 2, y_pos, f"Loyalty Points Earned: {loyalty_points}")
        
        # Footer
        c.setFont("Helvetica-Oblique", 10)
        c.drawCentredString(width / 2, 50, "Thank you for dining with us! Visit Again! 🌟")
        c.save()
        messagebox.showinfo("Invoice Generated", f"PDF Invoice saved as {pdf_file}")
        
    def finalize_order(self, event=None, points_redeemed=0):
        global total_sales
        if not self.current_customer_phone or not current_order_items:
            messagebox.showwarning("Warning", "No items to finalize.")
            return
        
        total = sum(i['total'] for i in current_order_items)
        
        discount_applied = False
        if messagebox.askyesno("Discount", "Apply a 10% discount?"):
            total *= 0.9
            discount_applied = True
            
        loyalty_discount = points_redeemed
        total -= loyalty_discount
            
        gift_used = None
        gift_amount_used = 0
        if messagebox.askyesno("Gift Card", "Use a gift card?"):
            code = ctk.CTkInputDialog(text="Enter gift card code:", title="Gift Card").get_input()
            if code:
                card = next((c for c in giftcards if c["code"] == code and c["status"] == "unused"), None)
                if card:
                    gift_used = code
                    if card["amount"] >= total:
                        gift_amount_used = total
                        card["amount"] -= total
                        total = 0
                        card["status"] = "used"
                    else:
                        gift_amount_used = card["amount"]
                        total -= card["amount"]
                        card["status"] = "used"
                    save_data()
                else:
                    messagebox.showerror("Gift Card Error", "Invalid or used gift card code.")
        
        total += total * 0.05  # Add 5% GST
        
        order_no = orders[-1]["orderNo"] + 1 if orders else 1
        loyalty_points_earned = self.update_loyalty(self.current_customer_phone, total, loyalty_discount)
        
        order = {
            "orderNo": order_no,
            "customer_phone": self.current_customer_phone,
            "items": current_order_items.copy(),
            "totalAmount": total,
            "discountApplied": discount_applied,
            "giftUsed": gift_used,
            "giftAmountUsed": gift_amount_used,
            "loyaltyPoints": loyalty_points_earned,
            "loyaltyDiscount": loyalty_discount,
            "status": "Pending",
            "time": str(datetime.datetime.now())
        }
        
        orders.append(order)
        save_data()
        total_sales += total
        
        for item in current_order_items:
            for dish in menu:
                if dish["name"] == item["name"]:
                    dish["stock"] -= item["qty"]
        save_data()
        
        messagebox.showinfo("Order Placed", f"Order #{order_no} placed. Total: Rs.{total:.2f}. Awaiting kitchen prep.")

        # Start a new thread for invoice generation to prevent UI lag
        threading.Thread(target=self.generate_invoice, args=(order,)).start()
        
        current_order_items.clear()
        self.current_customer_phone = None
        log_action(f"Finalized order {order_no}")
        self.update_menu_display()

# ---------------- Run the Application ----------------
if __name__ == "__main__":
    load_data()
    app = App()
    app.mainloop()
