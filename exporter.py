import os
from docx import Document
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH


class DocumentExporter:
    def __init__(self, template_path="template_order.docx"):
        self.template_path = template_path
        if not os.path.exists(self.template_path):
            self.create_default_template()

    def create_default_template(self):
        """Создает базовый файл шаблона template_order.docx, если он отсутствует."""
        doc = Document()

        style = doc.styles["Normal"]
        style.font.name = "Times New Roman"
        style.font.size = Pt(12)

        # Шапка автосервиса
        header = doc.add_paragraph(
            "ООО «АвтоСервис Профи»\nИНН 7701234567, г. Москва, ул. Автомобильная, д. 10"
        )
        header.alignment = WD_ALIGN_PARAGRAPH.RIGHT

        # Заголовок документа
        title = doc.add_paragraph()
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = title.add_run("ЗАКАЗ-НАРЯД (АКТ ВЫПОЛНЕННЫХ РАБОТ) № {{ORDER_ID}}")
        run.bold = True
        run.font.size = Pt(14)

        date_p = doc.add_paragraph("Дата и время записи: {{DATETIME}}")
        date_p.alignment = WD_ALIGN_PARAGRAPH.CENTER

        # Данные заказчика и автомобиля
        doc.add_paragraph("Заказчик (ФИО): {{CLIENT_NAME}}")
        doc.add_paragraph("Контактный телефон: {{CLIENT_PHONE}}")
        doc.add_paragraph(
            "Автомобиль: {{CAR_MODEL}} | Госномер: {{LICENSE_PLATE}} | VIN: {{VIN}}"
        )

        # Таблица оказанных услуг с исполнителями
        table = doc.add_table(rows=1, cols=5)
        table.style = "Table Grid"

        headers = ["№", "Наименование услуги / работы", "Исполнитель (Механик)", "Кол-во", "Стоимость, руб."]
        for i, text in enumerate(headers):
            cell = table.rows[0].cells[i]
            cell.text = text
            cell.paragraphs[0].runs[0].bold = True

        # Итоговая сумма
        total_p = doc.add_paragraph()
        total_p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        total_run = total_p.add_run("\nИтого к оплате: {{TOTAL_PRICE}} руб.")
        total_run.bold = True

        # Ответственные лица и подписи
        doc.add_paragraph("\nЗаказ оформил (Менеджер): {{MANAGER}}")
        doc.add_paragraph("Ответственные мастера: {{MECHANICS_LIST}}")
        doc.add_paragraph("\nРаботы сдал (Исполнитель): _______________ / _______________ /")
        doc.add_paragraph(
            "Работы принял, претензий не имею (Заказчик): _______________ / _______________ /"
        )

        doc.save(self.template_path)

    def _replace_in_paragraph(self, paragraph, replacements: dict):
        """Безопасная замена меток в абзаце с сохранением шрифта и жирности."""
        for key, value in replacements.items():
            if key in paragraph.text:
                for run in paragraph.runs:
                    if key in run.text:
                        run.text = run.text.replace(key, value)
                if key in paragraph.text:
                    paragraph.text = paragraph.text.replace(key, value)

    def export_work_order(self, order_data, output_dir="exports") -> str:
        """Заполняет шаблон списком услуг заказа и возвращает путь к готовому файлу."""
        if not order_data:
            raise ValueError("Данные заказа не найдены для экспорта.")

        os.makedirs(output_dir, exist_ok=True)
        data = dict(order_data)
        items = data.get("items", [])

        unique_mechanics = sorted({i["mechanic_info"] for i in items if i.get("mechanic_info")})
        mechanics_str = ", ".join(unique_mechanics) if unique_mechanics else "Не назначены"

        replacements = {
            "{{ORDER_ID}}": str(data["order_id"]),
            "{{DATETIME}}": str(data["appointment_datetime"]),
            "{{CLIENT_NAME}}": str(data["client_name"]),
            "{{CLIENT_PHONE}}": str(data["client_phone"]),
            "{{CAR_MODEL}}": str(data["brand_model"]),
            "{{LICENSE_PLATE}}": str(data["license_plate"]),
            "{{VIN}}": str(data["vin"]),
            "{{TOTAL_PRICE}}": f"{float(data['total_price']):.2f}",
            "{{MANAGER}}": str(data["manager_name"]),
            "{{MECHANICS_LIST}}": mechanics_str,
        }

        doc = Document(self.template_path)

        # Замена меток в абзацах
        for paragraph in doc.paragraphs:
            self._replace_in_paragraph(paragraph, replacements)

        # Динамическое заполнение первой таблицы всеми услугами заказа
        if doc.tables:
            table = doc.tables[0]
            # Удаляем лишние строки, если в шаблоне осталась строка-заглушка
            while len(table.rows) > 1:
                table._tbl.remove(table.rows[1]._tr)

            for idx, item in enumerate(items, start=1):
                row_cells = table.add_row().cells
                row_cells[0].text = str(idx)
                row_cells[1].text = str(item["service_name"])
                row_cells[2].text = str(item["mechanic_info"])
                row_cells[3].text = "1 усл."
                row_cells[4].text = f"{float(item['price']):.2f}"

        output_path = os.path.join(output_dir, f"Заказ_наряд_№{data['order_id']}.docx")
        doc.save(output_path)
        return os.path.abspath(output_path)