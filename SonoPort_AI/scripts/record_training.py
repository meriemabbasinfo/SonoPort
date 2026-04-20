import sounddevice as sd
from scipy.io.wavfile import write
import os

def record_live_training_data():
    # إنشاء مجلد جديد للبيانات الحية حتى لا نفقد الملفات القديمة
    folder = "training_data_live"
    if not os.path.exists(folder):
        os.makedirs(folder)

    # أسماء الحالات الستة
    labels = ["normalSound", "batteryIssues", "SeizedEngine", "starter", "thrownRod", "timingChaine"]

    print("="*50)
    print("🎙️ ورشة تسجيل البصمات الحية لميكروفون العرض 🎙️")
    print("="*50)

    for label in labels:
        input(f"\n📱 قربي هاتفك من حاسوبك، استعدي لتشغيل صوت [{label}]، ثم اضغطي ENTRÉE...")
        print(f"🔴 جاري تسجيل [{label}] لمدة 4 ثوانٍ... يرجى الهدوء")
        
        # التسجيل
        recording = sd.rec(int(4 * 44100), samplerate=44100, channels=1)
        sd.wait()
        
        # الحفظ
        filepath = os.path.join(folder, f"{label}.wav")
        write(filepath, 44100, recording)
        print(f"✅ تم الحفظ بنجاح: {filepath}")

    print("\n✨ انتهت عملية التسجيل! النظام الآن جاهز للتعلم من الميكروفون الخاص بك.")

if __name__ == "__main__":
    record_live_training_data()