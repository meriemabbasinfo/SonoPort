import customtkinter as ctk
import numpy as np
import xmlrpc.client
import threading
import time
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation

class SonoPortMasterConsole(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        self.title("SONOPORT | CENTRAL MAINTENANCE COMMAND")
        self.geometry("1300x900")
        ctk.set_appearance_mode("dark")

        # بيانات Odoo
        self.url = "http://localhost:8069"
        self.db = "SonoPort_DB"
        self.username = "meriemabbasinformatique@gmail.com"
        self.password = "SonoPort2026"

        self.latest_data = {
            "total": "00", "pending": "00", "active": "00",
            "status_text": "SYSTEM STATUS: INITIALIZING...",
            "status_color": "#00FBFF",
            "requests": []
        }
        
        self.running = True
        self.alert_detected_at = ""
        self._last_ids = [] 

        self.setup_ui()
        self.start_backend_service()
        self.update_ui_elements()

    def start_backend_service(self):
        self.backend_thread = threading.Thread(target=self.fetch_odoo_data_loop, daemon=True)
        self.backend_thread.start()

    def setup_ui(self):
        # 1. شريط الإحصائيات
        self.stats_frame = ctk.CTkFrame(self, height=100, fg_color="#0A0A0A", border_width=1, border_color="#1f538d")
        self.stats_frame.pack(fill="x", padx=20, pady=10)
        self.stats_frame.columnconfigure((0,1,2), weight=1)

        self.total_lbl = self.create_stat_card("TOTAL REQUESTS", 0)
        self.pending_lbl = self.create_stat_card("PENDING ASSIGNMENT", 1)
        self.active_lbl = self.create_stat_card("IN PROGRESS", 2)

        # 2. شريط الحالة
        self.health_frame = ctk.CTkFrame(self, height=50, fg_color="#111111", border_width=1, border_color="#333333")
        self.health_frame.pack(fill="x", padx=20, pady=5)
        self.health_status_lbl = ctk.CTkLabel(self.health_frame, text="...", font=("Orbitron", 14, "bold"))
        self.health_status_lbl.pack(pady=10)

        # 3. القسم الأوسط
        self.middle_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.middle_frame.pack(fill="both", expand=True, padx=20)

        self.viz_frame = ctk.CTkFrame(self.middle_frame, corner_radius=15, border_width=2, border_color="#00FBFF")
        self.viz_frame.pack(side="left", fill="both", expand=True, padx=10, pady=10)
        self.setup_oscilloscope()

        self.ctrl_frame = ctk.CTkFrame(self.middle_frame, width=300, fg_color="#111111")
        self.ctrl_frame.pack(side="right", fill="y", padx=10, pady=10)
        ctk.CTkLabel(self.ctrl_frame, text="OPERATIONS", font=("Orbitron", 16, "bold"), text_color="#00FF41").pack(pady=20)
        
        self.btn_refresh = ctk.CTkButton(self.ctrl_frame, text="FORCE SYNC", command=self.trigger_manual_sync, fg_color="#1f538d")
        self.btn_refresh.pack(pady=10, padx=20)

        # 4. قائمة الإشعارات
        self.list_frame = ctk.CTkScrollableFrame(self, height=350, label_text="ACTIVE MAINTENANCE PIPELINE", label_font=("Courier New", 14, "bold"))
        self.list_frame.pack(fill="both", padx=20, pady=10)

    def create_stat_card(self, title, col):
        card = ctk.CTkFrame(self.stats_frame, fg_color="transparent")
        card.grid(row=0, column=col, sticky="nsew", pady=10)
        ctk.CTkLabel(card, text=title, font=("Courier New", 11), text_color="#888888").pack()
        lbl = ctk.CTkLabel(card, text="00", font=("Orbitron", 28, "bold"), text_color="#00FBFF")
        lbl.pack()
        return lbl

    def setup_oscilloscope(self):
        plt.style.use('dark_background')
        self.fig, self.ax = plt.subplots(figsize=(6, 3), dpi=100)
        self.ax.set_ylim(-1.5, 1.5)
        self.ax.set_xlim(0, 100)
        self.ax.axis('off')
        self.line, = self.ax.plot([], [], color='#00FF41', lw=2.5, antialiased=True)
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.viz_frame)
        self.canvas.get_tk_widget().pack(fill="both", expand=True, padx=10, pady=10)
        self.x_data = np.arange(100)
        self.ani = FuncAnimation(self.fig, self.update_plot, interval=40, blit=True, cache_frame_data=False)

    def update_plot(self, frame):
        if self.latest_data["status_color"] == "#FF3131":
            y_data = 0.8 * np.sin(self.x_data / 2.0 + frame / 5.0) + 0.3 * np.sin(self.x_data / 1.0 + frame / 2.0)
        else:
            y_data = 0.4 * np.sin(self.x_data / 4.0 + frame / 8.0)
        y_data += np.random.normal(0, 0.05, 100)
        self.line.set_data(self.x_data, y_data)
        return self.line,

    def fetch_odoo_data_loop(self):
        while self.running:
            try:
                common = xmlrpc.client.ServerProxy(f'{self.url}/xmlrpc/2/common')
                uid = common.authenticate(self.db, self.username, self.password, {})
                models = xmlrpc.client.ServerProxy(f'{self.url}/xmlrpc/2/object')
                
                if uid:
                    pending = models.execute_kw(self.db, uid, self.password, 'maintenance.request', 'search_count', [[['user_id', '=', False], ['archive', '=', False]]])
                    total = models.execute_kw(self.db, uid, self.password, 'maintenance.request', 'search_count', [[]])
                    active = models.execute_kw(self.db, uid, self.password, 'maintenance.request', 'search_count', [[['archive', '=', False]]])
                    
                    reqs = models.execute_kw(self.db, uid, self.password, 'maintenance.request', 'search_read', 
                                            [[]], {'fields': ['name', 'equipment_id', 'user_id', 'archive'], 'limit': 15, 'order': 'id desc'})

                    # الوضع الافتراضي أو المبدئي
                    status_text = "✅ SYSTEM STATUS: HEALTHY / NormalSound"
                    status_color = "#00FF41"
                    
                    if reqs:
                        # نعتمد فقط على أول إشعار (النبض الأخير للآلة) لتحديد شكل الأوسيلوسكوب
                        top_req = reqs[0]
                        req_name_upper = top_req['name'].upper()
                        
                        # إذا كان الصوت الأخير الذي التقطه الـ AI طبيعياً أو تعافي
                        if "NORMAL" in req_name_upper or "RECOVERED" in req_name_upper:
                            self.alert_detected_at = "" 
                            status_text = "✅ SYSTEM STATUS: HEALTHY / NormalSound"
                            status_color = "#00FF41"
                            
                        # إذا كان الصوت الأخير هو إنذار
                        elif "AI ALERT" in req_name_upper:
                            if not self.alert_detected_at:
                                self.alert_detected_at = time.strftime("%H:%M:%S")
                            status_text = f"⚠️ CRITICAL: AI ALERT DETECTED | AT: {self.alert_detected_at}"
                            status_color = "#FF3131"
                            
                        # حالة انتقالية: لو كان هناك طلبات معلقة والاسم لا يحتوي كلمات الـ AI المعتادة
                        elif pending > 0:
                            status_text = f"⚠️ ATTENTION: {pending} PENDING ALERTS REQUIRE DISPATCH"
                            status_color = "#FFB300" # لون برتقالي للتنبيه الإداري دون تغيير نبض الآلة للخطر

                    self.latest_data.update({
                        "total": str(total).zfill(2), "pending": str(pending).zfill(2), "active": str(active).zfill(2),
                        "status_text": status_text, "status_color": status_color, "requests": reqs
                    })
                else:
                    print("Odoo Auth Failed!")
            except Exception as e:
                print(f"Connection Error: {e}")
            
            time.sleep(1) 

    def update_ui_elements(self):
        self.total_lbl.configure(text=self.latest_data["total"])
        self.pending_lbl.configure(text=self.latest_data["pending"])
        self.active_lbl.configure(text=self.latest_data["active"])
        self.health_status_lbl.configure(text=self.latest_data["status_text"], text_color=self.latest_data["status_color"])
        self.viz_frame.configure(border_color=self.latest_data["status_color"])
        self.line.set_color(self.latest_data["status_color"])

        current_req_ids = [r['id'] for r in self.latest_data["requests"]]
        
        if current_req_ids != self._last_ids:
            self._last_ids = current_req_ids
            
            for widget in self.list_frame.winfo_children(): 
                widget.destroy()
                
            for req in self.latest_data["requests"]:
                if req.get('archive'): continue
                
                row = ctk.CTkFrame(self.list_frame, fg_color="#1A1A1A")
                row.pack(fill="x", pady=5, padx=5)
                
                eq = req['equipment_id'][1] if req['equipment_id'] else "SONOPORT DEVICE"
                tech = req['user_id'][1] if req['user_id'] else "WAITING"
                
                row_text_color = "#FF3131" if not req['user_id'] and "NORMAL" not in req['name'].upper() else "white"

                ctk.CTkLabel(row, text=f"REQ: {req['name']} | EQ: {eq} | TECH: {tech}", 
                             font=("Courier New", 12), text_color=row_text_color).pack(side="left", padx=10)
                
                if not req['user_id'] and "NORMAL" not in req['name'].upper():
                    ctk.CTkButton(row, text="ASSIGN", width=80, height=22, fg_color="#1f538d",
                                 command=lambda r=req['id']: self.open_assign_dialog(r)).pack(side="right", padx=10)

        self.after(500, self.update_ui_elements)

    def trigger_manual_sync(self):
        if not self.backend_thread.is_alive():
            self.start_backend_service()

    def open_assign_dialog(self, req_id):
        threading.Thread(target=self._fetch_techs_and_show, args=(req_id,), daemon=True).start()

    def _fetch_techs_and_show(self, req_id):
        try:
            common = xmlrpc.client.ServerProxy(f'{self.url}/xmlrpc/2/common')
            uid = common.authenticate(self.db, self.username, self.password, {})
            models = xmlrpc.client.ServerProxy(f'{self.url}/xmlrpc/2/object')
            users = models.execute_kw(self.db, uid, self.password, 'res.users', 'search_read', 
                                     [[['share', '=', False]]], {'fields': ['id', 'name']})
            exclude = ["admin", "manager", "bot", "administrator"]
            techs = {u['name']: u['id'] for u in users if not any(x in u['name'].lower() for x in exclude)}
            self.after(0, lambda: self.show_popup(req_id, techs, uid, models))
        except: pass

    def show_popup(self, req_id, techs, uid, models):
        popup = ctk.CTkToplevel(self)
        popup.title("DISPATCH")
        popup.geometry("350x250")
        popup.attributes("-topmost", True)
        popup.grab_set()

        ctk.CTkLabel(popup, text="ASSIGN TECHNICIAN", font=("Orbitron", 14, "bold")).pack(pady=20)
        combo = ctk.CTkOptionMenu(popup, values=list(techs.keys()), width=220)
        combo.pack(pady=10)

        def confirm():
            t_id = techs[combo.get()]
            popup.destroy()
            threading.Thread(target=self._assign_worker, args=(req_id, t_id, uid, models), daemon=True).start()

        ctk.CTkButton(popup, text="CONFIRM", command=confirm, fg_color="#28a745").pack(pady=20)

    def _assign_worker(self, r_id, t_id, uid, models):
        try:
            models.execute_kw(self.db, uid, self.password, 'maintenance.request', 'write', [[r_id], {'user_id': t_id}])
        except: pass

if __name__ == "__main__":
    app = SonoPortMasterConsole()
    app.mainloop()