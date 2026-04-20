import os
import sys
import time
import xmlrpc.client

# حل مشكلة الـ Path لضمان عمل الاستيراد
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.append(current_dir)

try:
    from services.acquisition_service import AcquisitionService
    from services.ai_diagnostic_engine import AiDiagnosticEngine
except ModuleNotFoundError:
    from acquisition_service import AcquisitionService
    from ai_diagnostic_engine import AiDiagnosticEngine

class SonoPortLiveSystem:
    def __init__(self):
        self.acq = AcquisitionService(duration=3) 
        self.ai = AiDiagnosticEngine()
        self.url = "http://localhost:8069"
        self.db = "SonoPort_DB"
        self.username = "meriemabbasinformatique@gmail.com"
        self.password = "SonoPort2026"
        self.ai.load_and_train("training_data_live")

    def send_alert_to_odoo(self, diagnosis):
        try:
            common = xmlrpc.client.ServerProxy(f'{self.url}/xmlrpc/2/common')
            uid = common.authenticate(self.db, self.username, self.password, {})
            models = xmlrpc.client.ServerProxy(f'{self.url}/xmlrpc/2/object')

            # منطق تسمية التنبيه ليفهمه الـ Dashboard
            is_normal = "NORMAL" in diagnosis.upper()
            alert_name = f"✅ SYSTEM RECOVERED: {diagnosis}" if is_normal else f"⚠️ AI Alert: {diagnosis}"

            models.execute_kw(self.db, uid, self.password, 'maintenance.request', 'create', [{
                'name': alert_name,
                'description': f"Analysis result: {diagnosis}",
                'priority': '0' if is_normal else '3'
            }])
            print(f"🚀 [ODOO] Signal Sent: {alert_name}")
        except Exception as e:
            print(f"❌ [ODOO] Connection failed: {e}")

    def run_forever(self):
        print("\n🎧 SONOPORT ACTIVE: Monitoring Engine Sounds...")
        last_status = "Normal" 

        try:
            while True:
                audio_file = self.acq.record_audio()
                if audio_file:
                    current_result = self.ai.predict_status(audio_file)
                    print(f"🔍 [AI ANALYSIS]: {current_result}")

                    # تحويل النتيجة لحروف كبيرة للمقارنة المرنة
                    res_upper = current_result.upper()
                    last_upper = last_status.upper()

                    # 1. حالة اكتشاف عطل (ليس Normal وليس ضجيجاً)
                    if "NORMAL" not in res_upper and current_result not in ["Inconnu (Bruit dominant)", "NON_ENTRAINE", "ERREUR_LECTURE"]:
                        if res_upper != last_upper:
                            self.send_alert_to_odoo(current_result)
                            last_status = current_result
                            print(f"🔔 NEW ISSUE: {current_result}")
                    
                    # 2. حالة العودة للوضع الطبيعي (دعم Normal أو normalSound)
                    elif "NORMAL" in res_upper and "NORMAL" not in last_upper:
                        print(f"✅ System recovered from {last_status} to Normal state.")
                        self.send_alert_to_odoo("SYSTEM RECOVERED: NORMAL") 
                        last_status = "Normal"

                    if os.path.exists(audio_file):
                        os.remove(audio_file)
                
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n🛑 Stopped.")

if __name__ == "__main__":
    system = SonoPortLiveSystem()
    system.run_forever()