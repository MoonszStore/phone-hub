import random
import socket
import time
import threading
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.widget import Widget
from kivy.uix.camera import Camera
from kivy.core.window import Window
from kivy.core.clipboard import Clipboard
from kivy.graphics import Color, RoundedRectangle
from kivy.metrics import dp
from kivy.clock import Clock

from plyer import vibrator, notification, battery, accelerometer

Window.clearcolor = (0.07, 0.08, 0.11, 1)


# --- СТИЛЬНЫЕ ВИДЖЕТЫ ---
class ModernButton(Button):
    def __init__(self, bg_color=(0.22, 0.52, 0.96, 1), radius=18, **kwargs):
        super().__init__(**kwargs)
        self.background_normal = ''
        self.background_down = ''
        self.background_color = (0, 0, 0, 0)
        self.default_color = bg_color
        self.pressed_color = [c * 0.75 for c in bg_color[:3]] + [1]
        self.radius = [dp(radius)]

        with self.canvas.before:
            self.color_instruction = Color(*self.default_color)
            self.rect = RoundedRectangle(pos=self.pos, size=self.size, radius=self.radius)

        self.bind(pos=self.update_rect, size=self.update_rect, state=self.on_state_change)

    def update_rect(self, *args):
        self.rect.pos = self.pos
        self.rect.size = self.size

    def on_state_change(self, instance, value):
        self.color_instruction.rgba = self.pressed_color if value == 'down' else self.default_color


class ModernCard(BoxLayout):
    def __init__(self, bg_color=(0.13, 0.15, 0.20, 1), radius=24, **kwargs):
        super().__init__(**kwargs)
        with self.canvas.before:
            Color(*bg_color)
            self.rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(radius)])
        self.bind(pos=self.update_rect, size=self.update_rect)

    def update_rect(self, *args):
        self.rect.pos = self.pos
        self.rect.size = self.size


# --- ГЛАВНОЕ ПРИЛОЖЕНИЕ ---
class HardwareHubApp(App):
    def build(self):
        self.shake_active = False
        self.cam_widget = None

        root = BoxLayout(orientation='vertical', padding=[dp(18), dp(35), dp(18), dp(18)], spacing=dp(14))

        # Шапка + индикатор батареи
        header = BoxLayout(orientation='horizontal', size_hint=(1, None), height=dp(45))
        title = Label(text="Phone Hub", font_size='25sp', bold=True, color=(1, 1, 1, 1), halign='left')
        title.bind(size=title.setter('text_size'))

        self.bat_label = Label(text="АКБ: --%", font_size='15sp', bold=True, color=(0.3, 0.85, 0.5, 1), halign='right')
        self.bat_label.bind(size=self.bat_label.setter('text_size'))

        header.add_widget(title)
        header.add_widget(self.bat_label)
        root.add_widget(header)

        self.update_battery()

        # Рабочая область
        self.content = BoxLayout(orientation='vertical')
        root.add_widget(self.content)

        # Нижнее меню (3 вкладки)
        nav_card = ModernCard(
            orientation='horizontal',
            bg_color=(0.12, 0.14, 0.18, 1),
            size_hint=(1, None),
            height=dp(62),
            padding=dp(5),
            spacing=dp(6),
            radius=20
        )

        self.btn_tab1 = ModernButton(text="Система", bg_color=(0.22, 0.52, 0.96, 1), radius=15, font_size='14sp', bold=True)
        self.btn_tab1.bind(on_release=lambda x: self.switch_tab(1))

        self.btn_tab2 = ModernButton(text="Шейк", bg_color=(0.16, 0.18, 0.24, 1), radius=15, font_size='14sp', bold=True)
        self.btn_tab2.bind(on_release=lambda x: self.switch_tab(2))

        self.btn_tab3 = ModernButton(text="Сеть / Фото", bg_color=(0.16, 0.18, 0.24, 1), radius=15, font_size='14sp', bold=True)
        self.btn_tab3.bind(on_release=lambda x: self.switch_tab(3))

        nav_card.add_widget(self.btn_tab1)
        nav_card.add_widget(self.btn_tab2)
        nav_card.add_widget(self.btn_tab3)
        root.add_widget(nav_card)

        self.load_tools()
        return root

    def update_battery(self):
        try:
            status = battery.status
            pct = status.get('percentage', '?')
            charging = " ⚡" if status.get('isCharging') else ""
            self.bat_label.text = f"АКБ: {pct}%{charging}"
        except Exception:
            self.bat_label.text = "АКБ: н/д"

    def switch_tab(self, tab_num):
        # Сбрасываем цвета всех кнопок и выключаем датчики/камеру при уходе с вкладки
        for btn in (self.btn_tab1, self.btn_tab2, self.btn_tab3):
            btn.default_color = (0.16, 0.18, 0.24, 1)
            btn.color_instruction.rgba = btn.default_color
        self.stop_shake()
        self.stop_camera()

        active_color = (0.22, 0.52, 0.96, 1)
        if tab_num == 1:
            self.btn_tab1.default_color = active_color
            self.btn_tab1.color_instruction.rgba = active_color
            self.load_tools()
        elif tab_num == 2:
            self.btn_tab2.default_color = active_color
            self.btn_tab2.color_instruction.rgba = active_color
            self.load_shake()
        elif tab_num == 3:
            self.btn_tab3.default_color = active_color
            self.btn_tab3.color_instruction.rgba = active_color
            self.load_net_cam()

    # --- ВКЛАДКА 1: ВИБРО, PUSH И ПАРОЛИ ---
    def load_tools(self):
        self.content.clear_widgets()
        box = BoxLayout(orientation='vertical', spacing=dp(15))

        card1 = ModernCard(orientation='vertical', padding=dp(20), spacing=dp(12), size_hint=(1, None), height=dp(180))
        lbl1 = Label(text="Системный отклик", font_size='18sp', bold=True, color=(1, 1, 1, 1), halign='left', size_hint=(1, None), height=dp(25))
        lbl1.bind(size=lbl1.setter('text_size'))

        self.status_lbl = Label(text="Тест вибромотора и Push-уведомления", font_size='14sp', color=(0.65, 0.68, 0.75, 1), halign='left')
        self.status_lbl.bind(size=self.status_lbl.setter('text_size'))

        btn_vibe = ModernButton(text="Вибро + Push в шторку", size_hint=(1, None), height=dp(48), font_size='15sp', bold=True)
        btn_vibe.bind(on_release=self.trigger_hardware)

        card1.add_widget(lbl1)
        card1.add_widget(self.status_lbl)
        card1.add_widget(btn_vibe)

        card2 = ModernCard(orientation='vertical', padding=dp(20), spacing=dp(12), size_hint=(1, None), height=dp(180))
        lbl2 = Label(text="Генератор + Буфер обмена", font_size='18sp', bold=True, color=(1, 1, 1, 1), halign='left', size_hint=(1, None), height=dp(25))
        lbl2.bind(size=lbl2.setter('text_size'))

        self.pass_lbl = Label(text="Создаст пароль и скопирует в память", font_size='15sp', bold=True, color=(0.4, 0.75, 1, 1), halign='left')
        self.pass_lbl.bind(size=self.pass_lbl.setter('text_size'))

        btn_pass = ModernButton(text="Создать и скопировать", bg_color=(0.18, 0.68, 0.45, 1), size_hint=(1, None), height=dp(48), font_size='15sp', bold=True)
        btn_pass.bind(on_release=self.generate_and_copy)

        card2.add_widget(lbl2)
        card2.add_widget(self.pass_lbl)
        card2.add_widget(btn_pass)

        box.add_widget(card1)
        box.add_widget(card2)
        box.add_widget(Widget())
        self.content.add_widget(box)

    def trigger_hardware(self, instance):
        self.update_battery()
        try:
            vibrator.vibrate(0.25)
        except Exception:
            pass
        try:
            notification.notify(title="Python на связи!", message="Уведомление из Pydroid 3.", timeout=5)
            self.status_lbl.text = "Готово! Проверь верхнюю шторку."
            self.status_lbl.color = (0.3, 0.85, 0.5, 1)
        except Exception:
            self.status_lbl.text = "Вибро сработало!"

    def generate_and_copy(self, instance):
        chars = "abcdefghijkmnopqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789!@#$%"
        pwd = "".join(random.choice(chars) for _ in range(12))
        Clipboard.copy(pwd)
        try:
            vibrator.vibrate(0.08)
        except Exception:
            pass
        self.pass_lbl.text = f"{pwd}  (Скопировано!)"

    # --- ВКЛАДКА 2: АКСЕЛЕРОМЕТР ---
    def load_shake(self):
        self.content.clear_widgets()
        box = BoxLayout(orientation='vertical', spacing=dp(15))
        card = ModernCard(orientation='vertical', padding=dp(24), spacing=dp(20), size_hint=(1, None), height=dp(250))
        lbl_head = Label(text="Магический шар (Датчик)", font_size='19sp', bold=True, color=(1, 1, 1, 1), halign='center', size_hint=(1, None), height=dp(30))

        self.magic_lbl = Label(text="Потряси телефон\nили нажми кнопку ниже!", font_size='18sp', bold=True, color=(0.75, 0.8, 0.9, 1), halign='center')
        btn_test = ModernButton(text="Симулировать встряхивание", bg_color=(0.55, 0.35, 0.85, 1), size_hint=(1, None), height=dp(50), font_size='15sp', bold=True)
        btn_test.bind(on_release=lambda x: self.give_magic_answer())

        card.add_widget(lbl_head)
        card.add_widget(self.magic_lbl)
        card.add_widget(btn_test)
        box.add_widget(card)
        box.add_widget(Widget())
        self.content.add_widget(box)

        try:
            accelerometer.enable()
            self.shake_active = True
            Clock.schedule_interval(self.check_accelerometer, 0.1)
        except Exception:
            pass

    def check_accelerometer(self, dt):
        if not self.shake_active:
            return
        try:
            val = accelerometer.acceleration
            if val and val[0] is not None:
                force = (val[0] ** 2 + val[1] ** 2 + val[2] ** 2) ** 0.5
                if force > 16.5:
                    self.give_magic_answer()
        except Exception:
            pass

    def give_magic_answer(self):
        answers = ["Бесспорно, да!", "Однозначно нет.", "Действуй!", "Не торопись.", "100% успех!", "Спроси позже..."]
        try:
            vibrator.vibrate(0.15)
        except Exception:
            pass
        self.magic_lbl.text = random.choice(answers)
        self.magic_lbl.color = (0.95, 0.75, 0.25, 1)

    def stop_shake(self):
        self.shake_active = False
        Clock.unschedule(self.check_accelerometer)
        try:
            accelerometer.disable()
        except Exception:
            pass

    # --- ВКЛАДКА 3: WI-FI / СЕТЬ И КАМЕРА ---
    def load_net_cam(self):
        self.content.clear_widgets()
        box = BoxLayout(orientation='vertical', spacing=dp(14))

        # Карточка Сети (Wi-Fi / Мобильный интернет)
        net_card = ModernCard(orientation='vertical', padding=dp(18), spacing=dp(10), size_hint=(1, None), height=dp(165))
        lbl_net = Label(text="Wi-Fi и Сеть", font_size='18sp', bold=True, color=(1, 1, 1, 1), halign='left', size_hint=(1, None), height=dp(24))
        lbl_net.bind(size=lbl_net.setter('text_size'))

        local_ip = self.get_local_ip()
        self.net_info_lbl = Label(text=f"Локальный IP: {local_ip}\nПинг: нажми кнопку проверки", font_size='14sp', color=(0.7, 0.75, 0.85, 1), halign='left')
        self.net_info_lbl.bind(size=self.net_info_lbl.setter('text_size'))

        btn_ping = ModernButton(text="Проверить пинг до сети", bg_color=(0.22, 0.52, 0.96, 1), size_hint=(1, None), height=dp(44), font_size='14sp', bold=True)
        btn_ping.bind(on_release=self.run_ping_test)

        net_card.add_widget(lbl_net)
        net_card.add_widget(self.net_info_lbl)
        net_card.add_widget(btn_ping)

        # Карточка Камеры
        cam_card = ModernCard(orientation='vertical', padding=dp(18), spacing=dp(10), size_hint=(1, 1))
        lbl_cam = Label(text="Камера смартфона", font_size='18sp', bold=True, color=(1, 1, 1, 1), halign='left', size_hint=(1, None), height=dp(24))
        lbl_cam.bind(size=lbl_cam.setter('text_size'))

        self.cam_container = BoxLayout(orientation='vertical')
        self.cam_status = Label(text="Нажми «Включить камеру»\n(разреши доступ при запросе)", font_size='14sp', color=(0.65, 0.68, 0.75, 1), halign='center')
        self.cam_container.add_widget(self.cam_status)

        cam_btns = BoxLayout(orientation='horizontal', spacing=dp(10), size_hint=(1, None), height=dp(44))
        btn_start_cam = ModernButton(text="Включить камеру", bg_color=(0.18, 0.68, 0.45, 1), font_size='14sp', bold=True)
        btn_start_cam.bind(on_release=self.start_camera)
        btn_snap = ModernButton(text="Сделать фото", bg_color=(0.85, 0.45, 0.2, 1), font_size='14sp', bold=True)
        btn_snap.bind(on_release=self.take_photo)

        cam_btns.add_widget(btn_start_cam)
        cam_btns.add_widget(btn_snap)

        cam_card.add_widget(lbl_cam)
        cam_card.add_widget(self.cam_container)
        cam_card.add_widget(cam_btns)

        box.add_widget(net_card)
        box.add_widget(cam_card)
        self.content.add_widget(box)

    def get_local_ip(self):
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except Exception:
            return "Нет подключения"

    def run_ping_test(self, instance):
        self.net_info_lbl.text = f"Локальный IP: {self.get_local_ip()}\nЗамеряю пинг..."
        threading.Thread(target=self._ping_worker, daemon=True).start()

    def _ping_worker(self):
        try:
            start = time.time()
            sock = socket.create_connection(("8.8.8.8", 53), timeout=3)
            sock.close()
            ms = int((time.time() - start) * 1000)
            res = f"Локальный IP: {self.get_local_ip()}\nПинг до Google DNS: {ms} мс (Отлично!)"
        except Exception:
            res = f"Локальный IP: {self.get_local_ip()}\nНет доступа в интернет"
        Clock.schedule_once(lambda dt: setattr(self.net_info_lbl, 'text', res))

    def start_camera(self, instance):
        if self.cam_widget:
            return
        self.cam_container.clear_widgets()
        try:
            # index=0 — основная камера, index=1 — фронтальная
            self.cam_widget = Camera(index=0, resolution=(640, 480), play=True)
            self.cam_container.add_widget(self.cam_widget)
        except Exception as e:
            self.cam_container.add_widget(Label(text=f"Ошибка камеры: {e}", font_size='14sp'))

    def take_photo(self, instance):
        if not self.cam_widget:
            return
        try:
            filename = f"/sdcard/pydroid_photo_{int(time.time())}.png"
            self.cam_widget.export_to_png(filename)
            vibrator.vibrate(0.1)
            notification.notify(title="Фото сохранено!", message=f"Файл: {filename}", timeout=4)
        except Exception:
            pass

    def stop_camera(self):
        if self.cam_widget:
            self.cam_widget.play = False
            self.cam_widget = None


if __name__ == '__main__':
    HardwareHubApp().run()