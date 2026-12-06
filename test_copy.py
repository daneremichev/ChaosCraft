import time
import pyperclip
import pydirectinput
from pynput import keyboard

# Отключаем встроенную паузу pydirectinput, чтобы контролировать тайминги
pydirectinput.PAUSE = 0.0

def on_press(key):
    if key == keyboard.Key.down:
        print("\n--- ТЕСТ: pydirectinput (Shift + Ctrl+C) ---")
        
        # 1. Очищаем буфер
        pyperclip.copy("")
        time.sleep(0.1)
        
        print("1. Зажимаем Shift (через pydirectinput)...")
        pydirectinput.keyDown('shift')
        time.sleep(0.5) # Даем игре время зафиксировать Shift
        
        print("2. Отправляем Ctrl+C (через pydirectinput)...")
        pydirectinput.keyDown('ctrl')
        time.sleep(0.02)
        pydirectinput.keyDown('c')
        time.sleep(0.05)
        pydirectinput.keyUp('c')
        time.sleep(0.02)
        pydirectinput.keyUp('ctrl')
        
        # 3. Ждем обновления буфера
        time.sleep(1.0)
        
        # 4. Отпускаем Shift
        print("3. Отпускаем Shift...")
        pydirectinput.keyUp('shift')
        time.sleep(0.2)
        
        # 5. Читаем результат
        text = pyperclip.paste()
        
        if text:
            print("✅ УСПЕХ! Скопирован текст (первые 150 символов):")
            print("-" * 40)
            print(text[:150].replace('\n', ' | '))
            print("-" * 40)
            print("Это значит, что мы можем копировать предмет, НЕ отпуская Shift!")
        else:
            print("❌ ОШИБКА: Буфер обмена пуст.")
            print("Игра всё ещё блокирует копирование при зажатом Shift.")
            
def on_release(key):
    if key == keyboard.Key.esc:
        print("Выход из теста.")
        return False

print("=== ТЕСТ КОПИРОВАНИЯ (PYDIRECTINPUT) ===")
print("1. Переключитесь в игру (Alt+Tab).")
print("2. Наведите курсор на предмет (тултип должен быть виден).")
print("3. Нажмите Стрелку Вниз (↓).")
print("4. Вернитесь в консоль, чтобы увидеть результат.")
print("Нажмите ESC для выхода.")

with keyboard.Listener(on_press=on_press, on_release=on_release) as listener:
    listener.join()