import xmlrpc.client

class SonoPortOdooBridge:
    def __init__(self):
        # بيانات الاتصال (تأكدي من صحة الإيميل والباسورد الخاص بكِ)
        self.url = "http://localhost:8069"
        self.db = "SonoPort_DB"
        self.username = "meriemabbasinformatique@gmail.com"  # البريد الذي استخدمتيه لإنشاء قاعدة البيانات
        self.password = "SonoPort2026"          # كلمة المرور التي تدخلين بها إلى أودو
        
        # إجراء الاتصال والمصادقة
        try:
            common = xmlrpc.client.ServerProxy(f'{self.url}/xmlrpc/2/common')
            self.uid = common.authenticate(self.db, self.username, self.password, {})
            self.models = xmlrpc.client.ServerProxy(f'{self.url}/xmlrpc/2/object')
            if self.uid:
                print(f"✅ تم الاتصال بنجاح! UID: {self.uid}")
            else:
                print("❌ فشل الاتصال: تأكدي من الإيميل وكلمة المرور.")
        except Exception as e:
            print(f"❌ حدث خطأ أثناء الاتصال: {e}")

    def send_ai_alert(self, equipment_id, anomaly_type, confidence):
        """إرسال تنبيه من الـ AI إلى مدير الصيانة في أودو"""
        if not self.uid: return
        
        summary = f"⚠️ SonoPort: {anomaly_type} Detected"
        description = f"النظام رصد احتمال وجود عطل ({anomaly_type}) بدقة {confidence*100}%."

        # إنشاء الطلب في موديول الصيانة
        request_id = self.models.execute_kw(self.db, self.uid, self.password, 'maintenance.request', 'create', [{
            'name': summary,
            'description': description,
            'equipment_id': equipment_id,  # سنستخدم الرقم 1 هنا
            'priority': '3',               # أولوية قصوى
            'maintenance_type': 'preventive'
        }])
        return request_id

# --- تنفيذ الاختبار ---
if __name__ == "__main__":
    bridge = SonoPortOdooBridge()
    
    # هنا قمنا بتعديل السطر الأخير لاستخدام الـ ID رقم 1
    result = bridge.send_ai_alert(equipment_id=1, anomaly_type="Bearing Wear", confidence=0.88)
    
    if result:
        print(f"🚀 ممتاز! تم إرسال الطلب لأودو. رقم الطلب الجديد هو: {result}")
        print("اذهبي الآن لمتصفحك في صفحة Maintenance لتري النتيجة.")