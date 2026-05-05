import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import requests
import json
import os
from datetime import datetime

class CurrencyConverterApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Currency Converter")
        self.root.geometry("700x600")
        self.root.minsize(600, 500)

        # API настройки
        self.api_url = "https://v6.exchangerate-api.com/v6/{}/latest/{}"
        self.api_key = ""  # ← Вставьте ваш API-ключ здесь или в поле ввода
        
        # Данные
        self.currencies = []
        self.rates = {}
        self.history = []
        self.history_file = "conversion_history.json"
        
        self.setup_ui()
        self.load_currencies()
        self.load_history()

    def setup_ui(self):
        main = ttk.Frame(self.root, padding=15)
        main.pack(fill=tk.BOTH, expand=True)

        # 🔑 Поле для API-ключа
        api_frame = ttk.LabelFrame(main, text="API Configuration", padding=5)
        api_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(api_frame, text="API Key:").pack(side=tk.LEFT, padx=5)
        self.api_entry = ttk.Entry(api_frame, width=40, show="*")
        self.api_entry.pack(side=tk.LEFT, padx=5)
        self.api_entry.insert(0, self.api_key)
        ttk.Button(api_frame, text="💾 Сохранить ключ", command=self.save_api_key).pack(side=tk.LEFT, padx=10)

        # 🌐 Выбор валют
        input_frame = ttk.LabelFrame(main, text="Конвертация", padding=10)
        input_frame.pack(fill=tk.X, pady=5)

        # Сумма
        amt_frame = ttk.Frame(input_frame)
        amt_frame.pack(fill=tk.X, pady=5)
        ttk.Label(amt_frame, text="Сумма:").pack(side=tk.LEFT, padx=5)
        self.amount_var = tk.StringVar()
        self.amount_entry = ttk.Entry(amt_frame, textvariable=self.amount_var, width=20)
        self.amount_entry.pack(side=tk.LEFT, padx=5)
        self.amount_entry.bind('<KeyRelease>', self.validate_amount_input)

        # FROM / TO валюты
        curr_frame = ttk.Frame(input_frame)
        curr_frame.pack(fill=tk.X, pady=10)

        ttk.Label(curr_frame, text="Из:").grid(row=0, column=0, padx=10, sticky="e")
        self.from_currency = ttk.Combobox(curr_frame, state="readonly", width=15)
        self.from_currency.grid(row=0, column=1, padx=5)

        ttk.Label(curr_frame, text="В:").grid(row=0, column=2, padx=10, sticky="e")
        self.to_currency = ttk.Combobox(curr_frame, state="readonly", width=15)
        self.to_currency.grid(row=0, column=3, padx=5)

        # Кнопка конвертации
        ttk.Button(input_frame, text="🔄 Конвертировать", command=self.convert_currency).pack(pady=10)

        # Результат
        self.result_var = tk.StringVar(value="Результат появится здесь")
        ttk.Label(input_frame, textvariable=self.result_var, font=("Arial", 12, "bold"), foreground="#2196F3").pack()

        # 📊 История конвертаций
        hist_frame = ttk.LabelFrame(main, text="История операций", padding=5)
        hist_frame.pack(fill=tk.BOTH, expand=True, pady=10)

        # Таблица (Treeview)
        columns = ("date", "from", "to", "amount", "result", "rate")
        self.history_table = ttk.Treeview(hist_frame, columns=columns, show="headings", height=8)
        
        self.history_table.heading("date", text="Дата")
        self.history_table.heading("from", text="Из")
        self.history_table.heading("to", text="В")
        self.history_table.heading("amount", text="Сумма")
        self.history_table.heading("result", text="Результат")
        self.history_table.heading("rate", text="Курс")
        
        self.history_table.column("date", width=120)
        self.history_table.column("from", width=60)
        self.history_table.column("to", width=60)
        self.history_table.column("amount", width=80)
        self.history_table.column("result", width=80)
        self.history_table.column("rate", width=80)

        # Scrollbar
        scrollbar = ttk.Scrollbar(hist_frame, orient=tk.VERTICAL, command=self.history_table.yview)
        self.history_table.configure(yscrollcommand=scrollbar.set)
        
        self.history_table.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Кнопки управления историей
        btn_frame = ttk.Frame(main)
        btn_frame.pack(fill=tk.X, pady=5)
        ttk.Button(btn_frame, text="💾 Сохранить историю", command=self.save_history_manual).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="📂 Загрузить историю", command=self.load_history_manual).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="🗑️ Очистить историю", command=self.clear_history).pack(side=tk.LEFT, padx=5)

    def save_api_key(self):
        self.api_key = self.api_entry.get().strip()
        if self.api_key:
            messagebox.showinfo("Успех", "API-ключ сохранён!")
            self.load_currencies()
        else:
            messagebox.showwarning("Внимание", "API-ключ не может быть пустым")

    def validate_amount_input(self, event=None):
        """Разрешаем только цифры и точку"""
        val = self.amount_var.get()
        cleaned = ''.join(c for c in val if c.isdigit() or c == '.')
        if val != cleaned:
            self.amount_var.set(cleaned)

    def load_currencies(self):
        """Загрузка списка валют с API"""
        if not self.api_key:
            messagebox.showwarning("Внимание", "Сначала введите API-ключ!")
            return
            
        try:
            # Загружаем базовые курсы для USD для получения списка валют
            url = f"https://v6.exchangerate-api.com/v6/{self.api_key}/latest/USD"
            response = requests.get(url, timeout=10)
            data = response.json()
            
            if data.get("result") == "success":
                self.currencies = sorted(data.get("conversion_rates", {}).keys())
                self.from_currency['values'] = self.currencies
                self.to_currency['values'] = self.currencies
                self.from_currency.set("USD")
                self.to_currency.set("EUR")
                messagebox.showinfo("Успех", f"Загружено {len(self.currencies)} валют!")
            else:
                raise Exception(data.get("error-type", "Unknown API error"))
                
        except requests.exceptions.RequestException as e:
            messagebox.showerror("Ошибка сети", f"Не удалось подключиться к API:\n{e}")
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    def convert_currency(self):
        """Основная логика конвертации"""
        # 4. Проверка корректности ввода
        amount_str = self.amount_var.get().strip()
        from_curr = self.from_currency.get()
        to_curr = self.to_currency.get()
        
        # Валидация суммы
        if not amount_str:
            messagebox.showerror("Ошибка ввода", "Введите сумму!")
            return
            
        try:
            amount = float(amount_str)
            if amount <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Ошибка ввода", "Сумма должна быть положительным числом!")
            return
            
        if not from_curr or not to_curr:
            messagebox.showerror("Ошибка", "Выберите обе валюты!")
            return
            
        if not self.api_key:
            messagebox.showerror("Ошибка", "Введите API-ключ!")
            return

        # Запрос к API
        try:
            url = self.api_url.format(self.api_key, from_curr)
            response = requests.get(url, timeout=10)
            data = response.json()
            
            if data.get("result") != "success":
                raise Exception(data.get("error-type", "API error"))
                
            rates = data["conversion_rates"]
            if to_curr not in rates:
                raise Exception(f"Валюта {to_curr} не найдена")
                
            # Расчёт
            rate = rates[to_curr]
            result = amount * rate
            
            # Отображение результата
            self.result_var.set(f"{amount:.2f} {from_curr} = {result:.2f} {to_curr}\nКурс: 1 {from_curr} = {rate:.4f} {to_curr}")
            
            # Добавление в историю
            entry = {
                "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "from": from_curr,
                "to": to_curr,
                "amount": amount,
                "result": round(result, 2),
                "rate": round(rate, 4)
            }
            self.history.append(entry)
            self.update_history_table()
            self.save_history()  # Автосохранение
            
        except requests.exceptions.RequestException as e:
            messagebox.showerror("Ошибка сети", f"Не удалось получить курсы:\n{e}")
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    def update_history_table(self):
        """Обновление таблицы истории"""
        for item in self.history_table.get_children():
            self.history_table.delete(item)
        for entry in reversed(self.history):  # Новые сверху
            self.history_table.insert("", "end", values=(
                entry["date"],
                entry["from"],
                entry["to"],
                f"{entry['amount']:.2f}",
                f"{entry['result']:.2f}",
                entry["rate"]
            ))

    def save_history(self):
        """Автосохранение истории в JSON"""
        try:
            with open(self.history_file, "w", encoding="utf-8") as f:
                json.dump(self.history, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"Ошибка автосохранения: {e}")

    def save_history_manual(self):
        """Ручное сохранение в выбранный файл"""
        path = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON files", "*.json")]
        )
        if path:
            try:
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(self.history, f, ensure_ascii=False, indent=2)
                messagebox.showinfo("Успех", "История сохранена!")
            except Exception as e:
                messagebox.showerror("Ошибка", str(e))

    def load_history_manual(self):
        """Загрузка истории из файла"""
        path = filedialog.askopenfilename(filetypes=[("JSON files", "*.json")])
        if path:
            try:
                with open(path, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                if isinstance(loaded, list):
                    self.history = loaded
                    self.update_history_table()
                    messagebox.showinfo("Успех", "История загружена!")
                else:
                    raise ValueError("Неверный формат файла")
            except Exception as e:
                messagebox.showerror("Ошибка", f"Не удалось загрузить:\n{e}")

    def load_history(self):
        """Автозагрузка истории при старте"""
        if os.path.exists(self.history_file):
            try:
                with open(self.history_file, "r", encoding="utf-8") as f:
                    self.history = json.load(f)
                self.update_history_table()
            except Exception:
                pass  # Игнорируем ошибки при автозагрузке

    def clear_history(self):
        """Очистка истории"""
        if messagebox.askyesno("Подтверждение", "Очистить всю историю конвертаций?"):
            self.history = []
            self.update_history_table()
            self.save_history()
            messagebox.showinfo("Успех", "История очищена")

    def on_closing(self):
        """Сохранение перед закрытием"""
        self.save_history()
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = CurrencyConverterApp(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()