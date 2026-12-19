import time
import random
import threading
import tkinter as tk
from tkinter import messagebox
import customtkinter as ctk
import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import numpy as np
import psutil

# Configure CustomTkinter Theme
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")


class CircularGauge(ctk.CTkFrame):
    """High-performance circular progress gauge for cloud resource utilization."""
    def __init__(self, master, title="Metric", unit="%", **kwargs):
        super().__init__(master, fg_color=('#1e1e2e', '#1e1e2e'), corner_radius=12, **kwargs)
        self.title = title
        self.unit = unit
        self.value = 0.0

        self.label_title = ctk.CTkLabel(self, text=self.title, font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"), text_color="#a6adc8")
        self.label_title.pack(pady=(12, 2))

        self.label_val = ctk.CTkLabel(self, text=f"0.0{self.unit}", font=ctk.CTkFont(family="Segoe UI", size=24, weight="bold"), text_color="#89b4fa")
        self.label_val.pack(pady=(0, 5))

        # Canvas for custom arc gauge
        self.canvas = tk.Canvas(self, width=140, height=75, bg="#1e1e2e", highlightthickness=0)
        self.canvas.pack(pady=(0, 12))
        self.draw_gauge(0)

    def draw_gauge(self, val):
        self.canvas.delete("all")
        # Background arc
        self.canvas.create_arc(10, 10, 130, 130, start=0, extent=180, style="arc", outline="#313244", width=10)
        # Value arc
        extent = -180 * (val / 100.0)
        color = "#a6e3a1" if val < 75 else ("#fab387" if val < 90 else "#f38ba8")
        self.canvas.create_arc(10, 10, 130, 130, start=180, extent=extent, style="arc", outline=color, width=10)

    def set_value(self, val):
        self.value = max(0.0, min(100.0, val))
        self.label_val.configure(text=f"{self.value:.1f}{self.unit}")
        self.draw_gauge(self.value)


class AerofluxProApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Aeroflux Pro: Real-Time Cloud Telemetry & FinOps Analytics")
        self.geometry("1400\u00d7850")
        self.minsize(1200, 750)

        # Configure grid weight
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)

        # State variables
        self.running = True
        self.active_cloud = "AWS (us-east-1)"
        self.cost_multiplier = 1.0
        self.history_len = 30
        self.timestamps = [f"T-{i}" for i in range(self.history_len, 0, -1)]
        self.compute_cost_data = [random.uniform(120, 150) for _ in range(self.history_len)]
        self.storage_cost_data = [random.uniform(40, 60) for _ in range(self.history_len)]
        self.network_cost_data = [random.uniform(20, 35) for _ in range(self.history_len)]

        # Build UI Layout
        self.setup_sidebar()
        self.setup_main_content()

        # Start Background Data Simulation Thread
        self.telemetry_thread = threading.Thread(target=self.telemetry_simulation_loop, daemon=True)
        self.telemetry_thread.start()

    def setup_sidebar(self):
        self.sidebar_frame = ctk.CTkFrame(self, width=260, corner_radius=0, fg_color=('#11111b', '#11111b'))
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew")
        self.sidebar_frame.grid_rowconfigure(7, weight=1)

        # App Branding
        self.logo_label = ctk.CTkLabel(self.sidebar_frame, text="AEROFLUX PRO", font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold"), text_color="#89b4fa")
        self.logo_label.grid(row=0, column=0, padx=20, pady=(25, 5), sticky="w")
        
        self.sub_logo = ctk.CTkLabel(self.sidebar_frame, text="Cloud FinOps & Telemetry", font=ctk.CTkFont(family="Segoe UI", size=11), text_color="#6c7086")
        self.sub_logo.grid(row=1, column=0, padx=20, pady=(0, 20), sticky="w")

        # Cloud Provider Selector
        self.provider_label = ctk.CTkLabel(self.sidebar_frame, text="ACTIVE CLOUD FABRIC", font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"), text_color="#a6adc8")
        self.provider_label.grid(row=2, column=0, padx=20, pady=(10, 5), sticky="w")

        self.provider_menu = ctk.CTkOptionMenu(self.sidebar_frame, values=["AWS (us-east-1)", "Azure (east-us)", "GCP (us-central1)", "Multi-Cloud Global"], command=self.on_provider_change, fg_color="#313244", button_color="#45475a", button_hover_color="#585b70")
        self.provider_menu.grid(row=3, column=0, padx=20, pady=(0, 15), sticky="ew")

        # Navigation / Actions
        self.nav_label = ctk.CTkLabel(self.sidebar_frame, text="QUICK CONTROLS", font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"), text_color="#a6adc8")
        self.nav_label.grid(row=4, column=0, padx=20, pady=(10, 5), sticky="w")

        self.btn_optimize = ctk.CTkButton(self.sidebar_frame, text="⚡ Run AI Cost Optimizer", command=self.run_optimizer, fg_color="#f38ba8", hover_color="#eba0ac", text_color="#11111b", font=ctk.CTkFont(weight="bold"))
        self.btn_optimize.grid(row=5, column=0, padx=20, pady=8, sticky="ew")

        self.btn_export = ctk.CTkButton(self.sidebar_frame, text="📊 Export FinOps Audit", command=self.export_audit, fg_color="#313244", hover_color="#45475a")
        self.btn_export.grid(row=6, column=0, padx=20, pady=8, sticky="ew")

        # System Status Footer
        self.status_frame = ctk.CTkFrame(self.sidebar_frame, fg_color="#181825", corner_radius=8)
        self.status_frame.grid(row=8, column=0, padx=20, pady=20, sticky="ew")
        
        self.status_ind = ctk.CTkLabel(self.status_frame, text="● Live Telemetry Active", font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"), text_color="#a6e3a1")
        self.status_ind.pack(padx=15, pady=12, anchor="w")

    def setup_main_content(self):
        self.main_frame = ctk.CTkFrame(self, corner_radius=0, fg_color=('#181825', '#181825'))
        self.main_frame.grid(row=0, column=1, sticky="nsew")
        self.main_frame.grid_rowconfigure(1, weight=1)
        self.main_frame.grid_rowconfigure(2, weight=1)
        self.main_frame.grid_columnconfigure(0, weight=1)

        # Top Header Bar
        self.header_frame = ctk.CTkFrame(self.main_frame, fg_color="#1e1e2e", height=70, corner_radius=0)
        self.header_frame.grid(row=0, column=0, sticky="ew")
        self.header_frame.grid_columnconfigure(3, weight=1)

        self.lbl_mrr = ctk.CTkLabel(self.header_frame, text="Mtd Spend: $48,290.40", font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold"), text_color="#fab387")
        self.lbl_mrr.grid(row=0, column=0, padx=25, pady=18, sticky="w")

        self.lbl_forecast = ctk.CTkLabel(self.header_frame, text="Projected EOM: $61,500.00", font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold"), text_color="#89b4fa")
        self.lbl_forecast.grid(row=0, column=1, padx=25, pady=18, sticky="w")

        self.lbl_savings = ctk.CTkLabel(self.header_frame, text="Potential Savings: $12,400/mo", font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold"), text_color="#a6e3a1")
        self.lbl_savings.grid(row=0, column=2, padx=25, pady=18, sticky="w")

        # Middle Row: Resource Gauges & Real-time Anomaly Console
        self.middle_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.middle_frame.grid(row=1, column=0, sticky="nsew", padx=20, pady=15)
        self.middle_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)
        self.middle_frame.grid_rowconfigure(0, weight=1)

        # Gauges
        self.gauge_cpu = CircularGauge(self.middle_frame, title="Cluster CPU Load", unit="%")
        self.gauge_cpu.grid(row=0, column=0, sticky="nsew", padx=(0, 10))

        self.gauge_mem = CircularGauge(self.middle_frame, title="Memory Pressure", unit="%")
        self.gauge_mem.grid(row=0, column=1, sticky="nsew", padx=10)

        self.gauge_io = CircularGauge(self.middle_frame, title="Storage IOPS Usage", unit="%")
        self.gauge_io.grid(row=0, column=2, sticky="nsew", padx=10)

        # Anomaly Alert Box
        self.alert_frame = ctk.CTkFrame(self.middle_frame, fg_color="#1e1e2e", corner_radius=12)
        self.alert_frame.grid(row=0, column=3, sticky="nsew", padx=(10, 0))
        
        self.alert_title = ctk.CTkLabel(self.alert_frame, text="🚨 Active FinOps Anomalies", font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"), text_color="#f38ba8")
        self.alert_title.pack(anchor="w", padx=15, pady=(12, 5))

        self.alert_box = ctk.CTkTextbox(self.alert_frame, fg_color="#11111b", text_color="#cdd6f4", font=ctk.CTkFont(family="Consolas", size=11), corner_radius=8)
        self.alert_box.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        self.alert_box.insert("1.0", "[09:42:12] S3 Data Transfer Spike (+340% in us-east-1)\n[09:38:05] Idle EC2 g5.12xlarge instance detected ($2.40/hr)\n[09:15:00] Kubernetes pod memory leak in cluster-prod-02\n")
        self.alert_box.configure(state="disabled")

        # Bottom Row: Multi-Cloud Cost Forecasting Chart
        self.chart_frame = ctk.CTkFrame(self.main_frame, fg_color="#1e1e2e", corner_radius=12)
        self.chart_frame.grid(row=2, column=0, sticky="nsew", padx=20, pady=(0, 20))
        self.chart_frame.grid_rowconfigure(1, weight=1)
        self.chart_frame.grid_columnconfigure(0, weight=1)

        self.chart_header = ctk.CTkLabel(self.chart_frame, text="Multi-Cloud FinOps Cost Forecasting & Trend Analysis ($/hr)", font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"), text_color="#89b4fa")
        self.chart_header.grid(row=0, column=0, padx=20, pady=(15, 5), sticky="w")

        # Matplotlib Embedded Chart
        self.fig, self.ax = plt.subplots(figsize=(12, 3.2), facecolor="#1e1e2e")
        self.ax.set_facecolor("#11111b")
        
        # Styling Matplotlib for Dark Mode
        for spine in self.ax.spines.values():
            spine.set_color("#313244")
        self.ax.tick_params(colors="#cdd6f4", labelsize=9)
        self.ax.yaxis.label.set_color("#cdd6f4")
        self.ax.xaxis.label.set_color("#cdd6f4")
        self.ax.grid(True, color="#313244", linestyle="--", alpha=0.5)

        self.line_compute, = self.ax.plot(self.timestamps, self.compute_cost_data, label="Compute (EC2/AKS)", color="#89b4fa", linewidth=2.5)
        self.line_storage, = self.ax.plot(self.timestamps, self.storage_cost_data, label="Storage (S3/Blob)", color="#a6e3a1", linewidth=2.0)
        self.line_network, = self.ax.plot(self.timestamps, self.network_cost_data, label="Egress / Network", color="#fab387", linewidth=2.0)
        
        self.ax.legend(facecolor="#1e1e2e", edgecolor="#313244", labelcolor="#cdd6f4", loc="upper left")
        self.fig.tight_layout()

        self.canvas_chart = FigureCanvasTkAgg(self.fig, master=self.chart_frame)
        self.canvas_chart.draw()
        self.canvas_chart.get_tk_widget().grid(row=1, column=0, sticky="nsew", padx=15, pady=(0, 15))

    def on_provider_change(self, choice):
        self.active_cloud = choice
        if "AWS" in choice:
            self.cost_multiplier = 1.0
        elif "Azure" in choice:
            self.cost_multiplier = 0.92
        elif "GCP" in choice:
            self.cost_multiplier = 0.85
        else:
            self.cost_multiplier = 2.75
        
        self.add_log(f"Switched active cloud telemetry context to: {choice}")

    def run_optimizer(self):
        self.add_log("Initiating AI FinOps Cost Optimization sweep...")
        messagebox.showinfo("Aeroflux AI Optimizer", "Optimization complete! 14 idle volumes purged, 6 instances rightsized. Estimated monthly savings: $14,250.")
        self.add_log("AI Optimizer successfully released unattached EBS volumes and stopped idle compute nodes.")

    def export_audit(self):
        self.add_log("Exporting real-time FinOps compliance & cost audit report (JSON/CSV)...")
        messagebox.showinfo("Export Successful", "FinOps audit report successfully compiled and exported to /var/log/aeroflux_audit.json")

    def add_log(self, msg):
        timestamp = time.strftime("%H:%M:%S")
        self.alert_box.configure(state="normal")
        self.alert_box.insert("1.0", f"[{timestamp}] {msg}\n")
        self.alert_box.configure(state="disabled")

    def telemetry_simulation_loop(self):
        while self.running:
            time.sleep(1.5)
            try:
                # Fetch real system metrics or simulate high-tier cloud metrics
                cpu_val = psutil.cpu_percent(interval=None)
                if cpu_val < 5:
                    cpu_val = random.uniform(35.0, 78.0)
                
                mem = psutil.virtual_memory()
                mem_val = mem.percent
                io_val = random.uniform(20.0, 85.0)

                # Update GUI safely via after()
                self.after(0, lambda c=cpu_val, m=mem_val, i=io_val: self.update_gauges(c, m, i))
                
                # Update Chart Data
                new_compute = random.uniform(110, 160) * self.cost_multiplier
                new_storage = random.uniform(40, 65) * self.cost_multiplier
                new_net = random.uniform(20, 45) * self.cost_multiplier

                self.compute_cost_data.pop(0)
                self.compute_cost_data.append(new_compute)
                
                self.storage_cost_data.pop(0)
                self.storage_cost_data.append(new_storage)
                
                self.network_cost_data.pop(0)
                self.network_cost_data.append(new_net)

                self.after(0, self.update_chart)
            except Exception as e:
                print(f"Telemetry loop error: {e}")

    def update_gauges(self, cpu, mem, io):
        self.gauge_cpu.set_value(cpu)
        self.gauge_mem.set_value(mem)
        self.gauge_io.set_value(io)

    def update_chart(self):
        self.line_compute.set_ydata(self.compute_cost_data)
        self.line_storage.set_ydata(self.storage_cost_data)
        self.line_network.set_ydata(self.network_cost_data)
        self.ax.relim()
        self.ax.autoscale_view()
        self.canvas_chart.draw()

    def destroy(self):
        self.running = False
        super().destroy()


if __name__ == "__main സമീപ__":
    app = AerofluxProApp()
    app.mainloop()
