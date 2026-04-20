import sounddevice as sd
from scipy.io.wavfile import write
import os
from datetime import datetime

class AcquisitionService:
    def __init__(self, sample_rate=44100, duration=5, output_folder="audio_data"):
        """
        إعدادات الباكيج الأساسية
        sample_rate: جودة الصوت (44100 هرتز هي المعيار الاحترافي)
        duration: مدة التسجيل بالثواني
        """
        self.sample_rate = sample_rate
        self.duration = duration
        self.output_folder = output_folder
        self.ensure_folder_exists()

    def ensure_folder_exists(self):
        """التأكد من وجود مجلد حفظ البيانات"""
        if not os.path.exists(self.output_folder):
            os.makedirs(self.output_folder)

    # ---------------------------------------------------------
    # Use Case 1: Détection de l'entrée audio
    # ---------------------------------------------------------
    def check_audio_devices(self):
        """هذه الدالة تطبق حالة الاستخدام الأولى: اكتشاف المايكروفون"""
        print("\n--- فحص أجهزة الصوت المتصلة ---")
        devices = sd.query_devices()
        input_devices = [d for d in devices if d['max_input_channels'] > 0]
        
        if len(input_devices) > 0:
            print("✅ تم اكتشاف أجهزة إدخال صوتي بنجاح.")
            # طباعة اسم المايكروفون (مثل Hoco L20 إذا كان متصلاً)
            print(f"🎙️ المايكروفون الافتراضي: {sd.query_devices(sd.default.device[0])['name']}")
            return True
        else:
            print("❌ تحذير: لم يتم اكتشاف أي مايكروفون!")
            return False

    # ---------------------------------------------------------
    # Use Case 2: Gérer l'acquisition du flux audio
    # ---------------------------------------------------------
    def record_audio(self):
        """هذه الدالة تطبق حالة الاستخدام الثانية: سحب وتسجيل الصوت"""
        # الـ Include: يجب التأكد من وجود المايكروفون أولاً
        if not self.check_audio_devices():
            print("تعذر بدء التسجيل بسبب عدم وجود مايكروفون.")
            return None

        # إنشاء اسم فريد للملف بناءً على الوقت والتاريخ
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"engine_sound_{timestamp}.wav"
        filepath = os.path.join(self.output_folder, filename)

        print(f"\n🔴 جاري تسجيل صوت المحرك لمدة {self.duration} ثوانٍ... يرجى الهدوء.")
        
        try:
            # عملية التقاط الصوت الفعلي (Acquisition)
            recording = sd.rec(
                int(self.duration * self.sample_rate), 
                samplerate=self.sample_rate, 
                channels=1 # قناة واحدة (Mono) لأننا نحلل صوت محرك
            )
            sd.wait() # إيقاف الكود مؤقتاً حتى تنتهي الثواني المحددة
            
            # حفظ المصفوفة كملف صوتي WAV
            write(filepath, self.sample_rate, recording)
            print(f"💾 تم الالتقاط بنجاح! حُفظ الملف في: {filepath}")
            
            return filepath # إرجاع مسار الملف لكي يستخدمه محرك الذكاء الاصطناعي لاحقاً
            
        except Exception as e:
            print(f"❌ حدث خطأ أثناء التسجيل: {e}")
            return None