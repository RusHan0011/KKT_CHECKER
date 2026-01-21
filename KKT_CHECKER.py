from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException, NoSuchElementException, ElementNotInteractableException, StaleElementReferenceException
import logging
import os
import re
import time
from collections import defaultdict
from PySide6.QtWidgets import QApplication, QMainWindow, QTabWidget, QTextEdit, QPushButton, QProgressBar, QLabel, QVBoxLayout, QHBoxLayout, QWidget, QMessageBox
from PySide6.QtCore import QThread, Signal, Slot, QTimer
from PySide6.QtGui import QFont
from PySide6.QtGui import QGuiApplication  # Для работы с буфером обмена
from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QSpacerItem

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('kkt_check.log'),
        logging.StreamHandler()
    ]
)

chrome_options = Options()
chrome_options.add_argument("--no-sandbox")
chrome_options.add_argument("--headless")
chrome_options.add_argument("--disable-dev-shm-usage")
chrome_options.add_argument("--disable-gpu")
chrome_options.add_argument("--disable-notifications")
chrome_options.add_argument("--log-level=3")
chrome_options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36")
prefs = {"profile.default_content_setting_values.images": 2}
chrome_options.add_experimental_option("prefs", prefs)
service = Service("C:\\Users\\gomer\\Desktop\\My programms\\KKT_CHECKER\\chromedriver.exe")
driver = None

def init_driver():
    global driver
    try:
        driver = webdriver.Chrome(service=service, options=chrome_options)
        driver.set_page_load_timeout(30)
        logging.info("WebDriver успешно инициализирован")
        return None
    except WebDriverException as e:
        logging.error(f"Ошибка инициализации WebDriver: {str(e)}")
        return f"Ошибка инициализации драйвера: {str(e)}"

def setup_page(model):
    try:
        driver.get("https://kkt-online.nalog.ru/")
        logging.info("Открыта страница kkt-online.nalog.ru")
        
        if "captcha" in driver.page_source.lower():
            logging.warning("Обнаружен CAPTCHA")
            return "Ошибка: Сайт требует прохождения CAPTCHA. Попробуйте проверить вручную на kkt-online.nalog.ru."
        
        wait = WebDriverWait(driver, 10)
        WebDriverWait(driver, 10).until(
            lambda d: d.execute_script("return document.readyState") == "complete"
        )
        logging.info("Страница полностью загружена (document.readyState = complete)")
        
        try:
            overlays = driver.find_elements(By.CLASS_NAME, "modal")
            for overlay in overlays:
                driver.execute_script("arguments[0].style.display = 'none';", overlay)
            logging.info(f"Удалено {len(overlays)} оверлеев/модальных окон")
        except:
            logging.info("Оверлеи/модальные окна не найдены")
        
        try:
            clear_button = wait.until(EC.element_to_be_clickable((By.CLASS_NAME, "btn_kkt_empty")))
            clear_button.click()
            logging.info("Нажата кнопка 'Очистить'")
        except ElementNotInteractableException:
            driver.execute_script("arguments[0].click();", clear_button)
            logging.info("Нажата кнопка 'Очистить' через JavaScript")
        
        select_span = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "form#kkt-form .select2-selection--single")))
        try:
            select_span.click()
            logging.info("Кликнули на выпадающий список моделей в форме kkt-form")
        except ElementNotInteractableException:
            driver.execute_script("arguments[0].click();", select_span)
            logging.info("Кликнули на выпадающий список моделей через JavaScript")
        
        search_input = wait.until(EC.presence_of_element_located((By.CLASS_NAME, "select2-search__field")))
        search_input.send_keys(model)
        logging.info(f"Введена модель: {model}")
        
        try:
            option = wait.until(EC.element_to_be_clickable((By.XPATH, f"//li[normalize-space(text())='{model}']")))
            option.click()
            logging.info(f"Выбрана модель: {model}")
        except TimeoutException:
            logging.warning(f"Модель {model} не найдена в выпадающем списке")
            return f"Ошибка: Модель {model} не найдена в списке."
        
        return None
    except Exception as e:
        logging.error(f"Ошибка настройки страницы для модели {model}: {str(e)}")
        return f"Ошибка настройки страницы для модели {model}: {str(e)}"

def check_single_kkt(serial_number):
    try:
        wait = WebDriverWait(driver, 10)
        # Очистка формы перед вводом нового номера
        try:
            clear_button = wait.until(EC.element_to_be_clickable((By.CLASS_NAME, "btn_kkt_empty")))
            clear_button.click()
            logging.info("Нажата кнопка 'Очистить' перед новой проверкой")
            # Ожидание исчезновения блока результата после очистки
            wait.until(EC.invisibility_of_element_located((By.CSS_SELECTOR, ".form-card .submit-result.fns-message[style*='display: block']")))
            logging.info("Блок результата очищен")
        except Exception as e:
            logging.warning(f"Ошибка очистки формы или ожидания для {serial_number}: {str(e)}")
        
        # Повторный выбор модели после очистки
        model = determine_model(serial_number)
        if model:
            select_span = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "form#kkt-form .select2-selection--single")))
            try:
                select_span.click()
                logging.info("Кликнули на выпадающий список моделей")
            except ElementNotInteractableException:
                driver.execute_script("arguments[0].click();", select_span)
                logging.info("Кликнули на выпадающий список через JavaScript")
            
            search_input = wait.until(EC.presence_of_element_located((By.CLASS_NAME, "select2-search__field")))
            search_input.send_keys(model)
            try:
                option = wait.until(EC.element_to_be_clickable((By.XPATH, f"//li[normalize-space(text())='{model}']")))
                option.click()
                logging.info(f"Выбрана модель: {model}")
            except TimeoutException:
                logging.warning(f"Модель {model} не найдена в выпадающем списке")
                return f"{serial_number} - Ошибка: Модель {model} не найдена."

        serial_field = wait.until(EC.presence_of_element_located((By.ID, "kkt-serial-number")))
        serial_field.clear()
        serial_field.send_keys(serial_number)
        logging.info(f"Введен заводской номер: {serial_number}")
        
        submit_button = wait.until(EC.element_to_be_clickable((By.CLASS_NAME, "btn_kkt_check")))
        try:
            submit_button.click()
            logging.info("Нажата кнопка поиска")
        except ElementNotInteractableException:
            driver.execute_script("arguments[0].click();", submit_button)
            logging.info("Нажата кнопка поиска через JavaScript")
        
        WebDriverWait(driver, 10).until(
            lambda d: d.execute_script("return document.readyState") == "complete"
        )
        logging.info("JavaScript на странице завершил выполнение")
        
        retries = 3
        result_text = ""
        while retries > 0 and not result_text:
            try:
                result_container = wait.until(EC.visibility_of_element_located(
                    (By.CSS_SELECTOR, ".form-card .submit-result.fns-message[style*='display: block']")
                ))
                result_element = result_container.find_element(By.CSS_SELECTOR, ".fns-message__content div")
                result_text = result_element.text.strip()
                if result_text:
                    logging.info(f"Получен результат: {result_text}")
                    return f"{serial_number} - {result_text}"
                else:
                    logging.warning(f"Пустой текст результата для {serial_number}, retry {3 - retries}")
                    retries -= 1
                    time.sleep(0.2)
            except TimeoutException:
                retries -= 1
                logging.warning(f"Timeout для результата {serial_number}, retry {3 - retries}")
                time.sleep(0.2)
        
        if not result_text:
            driver.save_screenshot("empty_result_screenshot.png")
            logging.error(f"Пустой результат после попыток для {serial_number}")
            return f"{serial_number} - Ошибка: Пустой результат (проверьте скриншот)"
    
    except TimeoutException as e:
        driver.save_screenshot("error_screenshot.png")
        with open("error_page.html", "w", encoding="utf-8") as f:
            f.write(driver.page_source)
        logging.error(f"TimeoutException: {str(e)}")
        return f"{serial_number} - Ошибка: Не удалось загрузить элементы. Попробуйте позже."
    except NoSuchElementException as e:
        driver.save_screenshot("error_screenshot.png")
        with open("error_page.html", "w", encoding="utf-8") as f:
            f.write(driver.page_source)
        logging.error(f"NoSuchElementException: {str(e)}")
        return f"{serial_number} - Ошибка: Элемент не найден."
    except ElementNotInteractableException as e:
        logging.error(f"ElementNotInteractableException: {str(e)}")
        return f"{serial_number} - Ошибка: Элемент не доступен."
    except WebDriverException as e:
        logging.error(f"WebDriverException: {str(e)}")
        return f"{serial_number} - Ошибка при работе с сайтом: {str(e)}"
    except Exception as e:
        logging.error(f"Неизвестная ошибка: {str(e)}")
        return f"{serial_number} - Неизвестная ошибка: {str(e)}"

class CheckThread(QThread):
    update_signal = Signal(str)
    progress_signal = Signal(int)
    finished_signal = Signal()

    def __init__(self, serial_numbers):
        super().__init__()
        self.serial_numbers = serial_numbers
    
    def run(self):
        try:
            error = init_driver()
            if error:
                self.update_signal.emit(error + "\n")
                return
            
            models_serials = defaultdict(list)
            results = []
            for serial in self.serial_numbers:
                model = determine_model(serial)
                if model:
                    models_serials[model].append(serial)
                else:
                    results.append(f"{serial} - Ошибка: Неизвестная модель (префикс не распознан)")
                    logging.warning(f"Пропущен {serial} из-за неизвестной модели")
            
            total_serials = sum(len(group) for group in models_serials.values())
            current_progress = 0
            
            for model, group_serials in models_serials.items():
                self.update_signal.emit(f"\nГруппа для модели {model}: {len(group_serials)} номеров\n")
                error = setup_page(model)
                if error:
                    for serial in group_serials:
                        results.append(f"{serial} - {error}")
                    continue
                
                for serial in group_serials:
                    result = check_single_kkt(serial)
                    results.append(result)
                    logging.info(f"Результат для серийного номера {serial} (модель {model}): {result}")
                    time.sleep(0.2)
                    self.update_signal.emit(result + "\n")
                    current_progress += 1
                    self.progress_signal.emit(int(current_progress / total_serials * 100))
            
            self.update_signal.emit("\nРезультаты сохранены в kkt_results.txt\n")
            with open("kkt_results.txt", "a", encoding="utf-8") as f:
                f.write("\n".join(results) + "\n")
            logging.info("Результаты проверки сохранены в kkt_results.txt")
        except Exception as e:
            self.update_signal.emit(f"Ошибка: {str(e)}\n")
            logging.error(f"Ошибка работы программы: {str(e)}")
        finally:
            if driver:
                driver.quit()
                logging.info("WebDriver закрыт")
            self.finished_signal.emit()

class KKTCheckerApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("KKT Checker")
        self.resize(900, 800)
        self.init_ui()
        
    def init_ui(self):
        # Оформление   
        stylesheet = """
            QMainWindow {
                background-color: qlineargradient(x1:1, y1:1, x2:0, y2:0, stop:0 #510087, stop:0.427447 #293D84, stop:1 #FFCD50);;
            }
        """ 
        self.setStyleSheet(stylesheet)
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)
        
        self.tab_widget = QTabWidget()
        layout.addWidget(self.tab_widget)
        
        # Вкладка "Проверить ККТ"
        check_tab = QWidget()
        check_layout = QVBoxLayout(check_tab)
        check_label = QLabel("Введите серийные номера (каждый на новой строке):")
        check_layout.addWidget(check_label)
        self.check_input = QTextEdit()
        self.check_input.setFont(QFont("Courier", 10))
        check_layout.addWidget(self.check_input)
        self.check_button = QPushButton("Проверить")
        self.check_button.clicked.connect(self.run_check_kkt)
        check_layout.addWidget(self.check_button)
        self.insert_button = QPushButton("Вставить из буфера обмена")
        self.insert_button.clicked.connect(self.insert_from_clipboard)
        check_layout.addWidget(self.insert_button)
        self.check_clear_button = QPushButton("Очистить")
        self.check_clear_button.clicked.connect(self.clear_check_input)
        check_layout.addWidget(self.check_clear_button)
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setVisible(False)
        check_layout.addWidget(self.progress_bar)
        output_label = QLabel("Результаты:")
        check_layout.addWidget(output_label)
        self.check_output = QTextEdit()
        self.check_output.setReadOnly(True)
        self.check_output.setFont(QFont("Courier", 10))
        check_layout.addWidget(self.check_output)
        self.tab_widget.addTab(check_tab, "Проверить ККТ")
        
        # Вкладка "Форматировать список"
        format_tab = QWidget()
        format_layout = QVBoxLayout(format_tab)
        format_label = QLabel("Введите серийные номера с порядковыми (каждый на новой строке):")
        format_layout.addWidget(format_label)
        self.format_input = QTextEdit()
        self.format_input.setFont(QFont("Courier", 10))
        format_layout.addWidget(self.format_input)
        self.format_button = QPushButton("Форматировать")
        self.format_button.clicked.connect(self.run_format_serials)
        format_layout.addWidget(self.format_button)
        self.copy_button = QPushButton("Копировать результат в буфер обмена")
        self.copy_button.clicked.connect(self.copy_to_clipboard)
        format_layout.addWidget(self.copy_button)
        self.format_clear_button = QPushButton("Очистить")
        self.format_clear_button.clicked.connect(self.clear_format_input)
        format_layout.addWidget(self.format_clear_button)
        format_output_label = QLabel("Форматированный список:")
        format_layout.addWidget(format_output_label)
        self.format_output = QTextEdit()
        self.format_output.setReadOnly(True)
        self.format_output.setFont(QFont("Courier", 10))
        format_layout.addWidget(self.format_output)
        self.tab_widget.addTab(format_tab, "Форматировать список")

        # Вкладка "?"
        help_tab = QWidget()
        main_layout = QHBoxLayout()
        help_layout = QVBoxLayout()
        
        # Первый логотип
        logo1_label = QLabel()
        pixmap1 = QPixmap("logo1.png")
        logo1_label.setPixmap(pixmap1.scaled(600, 600, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        logo1_label.setAlignment(Qt.AlignCenter)
        help_layout.addWidget(logo1_label)

        spacer = QSpacerItem(0, 20)
        help_layout.addSpacerItem(spacer)

        instruction_text = QLabel("                                             <b>Инструкция по использованию программы</b><br><br>"
                                  "   • Чтобы отформатировать список (удалить порядковые номера):<br>"
                                  "1. Во вкладке 'Форматировать список', вставьте список серийных номеров, скопированных из админки oplata.tbank.ru<br>"
                                  "2. Нажмите 'Форматировать' чтобы удалить порядковые номера<br>"
                                  "3. Чтобы быстро скопировать отформатированный список, нажмите 'Скопировать результат в буфер обмена'<br><br>"

                                  "   • Чтобы проверить ККТ (AQSI5-Ф, AQSI6-Ф) в налоговой:<br>"
                                  "1. Во вкладке 'Проверка ККТ' вставьте список серийных номеров (каждый на новой строке)<br>"
                                  "2. Нажмите кнопку 'Проверить'<br>"
                                  "3. Дождитесь окончания проверки (пока значения шкалы прогресса не станет 100%)<br>"
                                  "4. Результаты будут показаны в окне вывода, а также сохранены в файле kkt_results в корневой папке")
        instruction_text.setWordWrap(True)
        instruction_text.setAlignment(Qt.AlignLeft)
        instruction_text.setTextFormat(Qt.RichText)
        instruction_text.setStyleSheet("font-size: 10pt;")
        help_layout.addWidget(instruction_text)

        help_layout.addStretch()
        
        legal_info = QLabel("Данное программное обеспечение предназначено исключительно для внутреннего использования отдела ГПТР компании Т-Банк. "
                           "Все данные, полученные через сайт ФНС, защищены законодательством РФ об авторских правах и конфиденциальности. "
                           "Использование вне компании запрещено без письменного разрешения.<br>"
                           "                                        Rushan Nezametdinov © 2024-2025. All rights reserved")
        legal_info.setWordWrap(True)
        legal_info.setAlignment(Qt.AlignLeft)
        legal_info.setTextFormat(Qt.RichText)
        legal_info.setStyleSheet("font-size: 9pt; color: #808080;")
        help_layout.addWidget(legal_info)

        main_layout.addStretch()
        main_layout.addLayout(help_layout)
        main_layout.addStretch()
        help_tab.setLayout(main_layout)
        
        self.tab_widget.addTab(help_tab, "?")
        
        # Кнопка выхода
        exit_button = QPushButton("Выход")
        exit_button.clicked.connect(QApplication.instance().quit)
        layout.addWidget(exit_button)

    def insert_from_clipboard(self):
        clipboard = QGuiApplication.clipboard()
        self.check_input.setText(clipboard.text())

    def copy_to_clipboard(self):
        clipboard = QGuiApplication.clipboard()
        clipboard.setText(self.format_output.toPlainText())

    def clear_check_input(self):
        self.check_input.clear()
    
    def clear_format_input(self):
        self.format_input.clear()
    
    def run_check_kkt(self):
        serial_numbers = [serial.strip() for serial in self.check_input.toPlainText().split('\n') if serial.strip()]
        if not serial_numbers:
            QMessageBox.critical(self, "Ошибка", "Укажите хотя бы один серийный номер.")
            return
        
        self.check_output.clear()
        self.check_output.append("Проверяю ККТ в реестре ФНС...\n")
        self.check_button.setEnabled(False)
        self.progress_bar.setValue(0)
        self.progress_bar.setVisible(True)
        
        self.check_thread = CheckThread(serial_numbers)
        self.check_thread.update_signal.connect(self.update_check_output)
        self.check_thread.progress_signal.connect(self.update_progress)
        self.check_thread.finished_signal.connect(self.finish_check)
        self.check_thread.start()
    
    @Slot(str)
    def update_check_output(self, text):
        # Удаляем лишние пробелы и добавляем перенос строки
        text = text.strip() + "\n"
        
        if "Группа" in text or "Результаты" in text or "Проверяю" in text:
            self.check_output.append(text)
        else:
            # Убираем лишние переносы и объединяем текст для проверки
            cleaned_text = text.replace("\n", " ").strip()
            if "Экземпляр ККТ включен в реестр ККТ, не зарегистрирован в налоговых органах" in cleaned_text:
                styled_text = text.replace("\n", "") + "<span style='color: green;'>✔️</span>\n"
            elif "ККТ снята с учета в одностороннем порядке по инициативе налогового органа" in cleaned_text:
                styled_text = text.replace("\n", " ") + "<span style='color: red;'>❌</span>\n"
            elif "Экземпляр ККТ включен в реестр ККТ, зарегистрирован в налоговых органах" in cleaned_text:
                styled_text = text.replace("\n", "") + "<span style='color: red;'>❌</span>\n"
            elif "Экземпляр ККТ не включен в реестр ККТ" in cleaned_text:
                styled_text = text.replace("\n", "") + "<span style='color: red;'>✖️</span>\n"
            else:
                styled_text = text
            self.check_output.append(styled_text)
    
    @Slot(int)
    def update_progress(self, value):
        self.progress_bar.setValue(value)
    
    @Slot()
    def finish_check(self):
        self.progress_bar.setVisible(False)
        self.check_button.setEnabled(True)
    
    def run_format_serials(self):
        serial_numbers = [serial.strip() for serial in self.format_input.toPlainText().split('\n') if serial.strip()]
        if not serial_numbers:
            QMessageBox.critical(self, "Ошибка", "Укажите хотя бы один серийный номер.")
            return
        
        self.format_output.clear()
        cleaned_serials = format_serials(serial_numbers)
        if not cleaned_serials:
            self.format_output.append("Ошибка: После очистки не осталось валидных серийных номеров.\n")
            return
        
        self.format_output.append("\n".join(cleaned_serials) + "\n")
        with open("formatted_serials.txt", "a", encoding="utf-8") as f:
            f.write("\n".join(cleaned_serials) + "\n")
        logging.info(f"Очищенный список: {cleaned_serials}, сохранен в formatted_serials.txt")

def determine_model(serial):
    prefix = serial.replace(" ", "").replace("-", "")[:4]
    if prefix in ['1002', '1006']:
        return "AQSI5-Ф"
    elif prefix == '1010':
        return "AQSI6-Ф"
    else:
        logging.warning(f"Неизвестный префикс для {serial}: {prefix}")
        return None

def format_serials(serial_numbers):
    cleaned_serials = [re.sub(r'^\d+[).\-\)]\s*', '', serial) for serial in serial_numbers]
    cleaned_serials = [serial for serial in cleaned_serials if serial.strip()]
    return cleaned_serials

if __name__ == '__main__':
    app = QApplication([])
    app.setStyle('Fusion')
    window = KKTCheckerApp()
    window.show()
    app.exec()