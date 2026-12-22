import re
from datetime import datetime, time
import flet as ft
from database import DatabaseManager
from exporter import DocumentExporter


class AutoServiceApp:
    def __init__(self, page: ft.Page):
        self.page = page
        self.db = DatabaseManager()
        self.exporter = DocumentExporter()
        self.current_user = None

        self.page.title = "ИС «АвтоСервис Профи» — Учет оказания услуг"
        self.page.theme_mode = ft.ThemeMode.LIGHT
        self.page.theme = ft.Theme(color_scheme_seed=ft.Colors.BLUE_GREY)
        self.page.window.width = 1280
        self.page.window.height = 800
        self.page.padding = 0

        self.show_login_view()

    def notify(self, message: str, is_error: bool = False):
        """Единый механизм вывода информационных сообщений и ошибок пользователю."""
        snack = ft.SnackBar(
            content=ft.Text(message, color=ft.Colors.WHITE, weight=ft.FontWeight.W_500),
            bgcolor=ft.Colors.RED_700 if is_error else ft.Colors.GREEN_700,
            duration=4000,
        )
        self.page.overlay.append(snack)
        snack.open = True
        self.page.update()

    # =========================================================================
    # 1. ЭКРАН АВТОРИЗАЦИИ
    # =========================================================================
    def show_login_view(self):
        self.page.controls.clear()

        login_field = ft.TextField(label="Логин", prefix_icon=ft.Icons.PERSON, width=320)
        pass_field = ft.TextField(
            label="Пароль",
            prefix_icon=ft.Icons.LOCK,
            password=True,
            can_reveal_password=True,
            width=320,
        )

        def on_login(e):
            login = (login_field.value or "").strip()
            pwd = (pass_field.value or "").strip()
            if not login or not pwd:
                self.notify("Ошибка входа: заполните логин и пароль.", is_error=True)
                return

            user = self.db.authenticate(login, pwd)
            if not user:
                self.notify("Ошибка входа: неверный логин или пароль. Проверьте раскладку.", is_error=True)
                return

            self.current_user = dict(user)
            self.notify(f"Добро пожаловать, {self.current_user['full_name']}!")
            self.show_main_view()

        card = ft.Card(
            elevation=4,
            content=ft.Container(
                padding=35,
                width=400,
                content=ft.Column(
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=18,
                    controls=[
                        ft.Icon(ft.Icons.CAR_REPAIR, size=54, color=ft.Colors.BLUE_GREY_700),
                        ft.Text("АвтоСервис Профи", size=24, weight=ft.FontWeight.BOLD),
                        ft.Text("Вход в информационную систему", color=ft.Colors.GREY_700),
                        login_field,
                        pass_field,
                        ft.FilledButton(
                            "Войти в систему",
                            icon=ft.Icons.LOGIN,
                            width=320,
                            height=45,
                            on_click=on_login,
                        ),
                    ],
                ),
            ),
        )

        self.page.add(
            ft.Container(
                expand=True,
                bgcolor=ft.Colors.BLUE_GREY_50,
                alignment=ft.Alignment.CENTER,
                content=card,
            )
        )
        self.page.update()

    # =========================================================================
    # 2. ГЛАВНОЕ ОКНО С НАВИГАЦИЕЙ ПО РОЛЯМ
    # =========================================================================
    def show_main_view(self):
        self.page.controls.clear()
        role = self.current_user["role"]

        nav_items = []
        if role in ("admin", "manager"):
            nav_items.extend([
                ft.NavigationRailDestination(icon=ft.Icons.CALENDAR_MONTH, label="Записи и заказы"),
                ft.NavigationRailDestination(icon=ft.Icons.PEOPLE, label="Клиенты и авто"),
                ft.NavigationRailDestination(icon=ft.Icons.BUILD, label="Услуги (Прайс)"),
            ])
        if role == "mechanic":
            nav_items.extend([
                ft.NavigationRailDestination(icon=ft.Icons.ASSIGNMENT_ADD, label="Свободные заказы"),
                ft.NavigationRailDestination(icon=ft.Icons.ENGINEERING, label="Мои заказы"),
            ])
        if role == "admin":
            nav_items.extend([
                ft.NavigationRailDestination(icon=ft.Icons.BADGE, label="Сотрудники"),
                ft.NavigationRailDestination(icon=ft.Icons.BAR_CHART, label="Статистика"),
            ])

        self.content_area = ft.Container(expand=True, padding=25)

        def on_nav_change(e):
            idx = e.control.selected_index
            label = nav_items[idx].label
            self.load_tab(label)

        rail = ft.NavigationRail(
            selected_index=0,
            label_type=ft.NavigationRailLabelType.ALL,
            min_width=110,
            bgcolor=ft.Colors.BLUE_GREY_50,
            destinations=nav_items,
            on_change=on_nav_change,
        )

        role_names = {"admin": "Администратор", "manager": "Менеджер", "mechanic": "Механик"}
        top_bar = ft.Container(
            bgcolor=ft.Colors.BLUE_GREY_800,
            padding=ft.Padding.symmetric(horizontal=20, vertical=12),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Row(
                        controls=[
                            ft.Icon(ft.Icons.CAR_REPAIR, color=ft.Colors.WHITE),
                            ft.Text(
                                "ИС Учет оказания услуг автосервиса",
                                color=ft.Colors.WHITE,
                                size=18,
                                weight=ft.FontWeight.BOLD,
                            ),
                        ]
                    ),
                    ft.Row(
                        controls=[
                            ft.Text(
                                f"{self.current_user['full_name']} ({role_names.get(role, role)})",
                                color=ft.Colors.WHITE_70,
                            ),
                            ft.OutlinedButton(
                                "Выход",
                                icon=ft.Icons.LOGOUT,
                                style=ft.ButtonStyle(color=ft.Colors.WHITE),
                                on_click=lambda _: self.show_login_view(),
                            ),
                        ]
                    ),
                ],
            ),
        )

        self.page.add(
            ft.Column(
                expand=True,
                spacing=0,
                controls=[
                    top_bar,
                    ft.Row(expand=True, spacing=0, controls=[rail, self.content_area]),
                ],
            )
        )
        self.load_tab(nav_items[0].label)

    def load_tab(self, label: str):
        if label == "Записи и заказы":
            self.content_area.content = self.build_orders_tab()
        elif label == "Клиенты и авто":
            self.content_area.content = self.build_clients_tab()
        elif label == "Услуги (Прайс)":
            self.content_area.content = self.build_services_tab()
        elif label == "Свободные заказы":
            self.content_area.content = self.build_free_orders_tab()
        elif label == "Мои заказы":
            self.content_area.content = self.build_my_orders_tab()
        elif label == "Сотрудники":
            self.content_area.content = self.build_users_tab()
        elif label == "Статистика":
            self.content_area.content = self.build_stats_tab()
        self.page.update()

    # =========================================================================
    # 3. ВКЛАДКА «ЗАПИСИ И ЗАКАЗ-НАРЯДЫ»
    # =========================================================================
    def build_orders_tab(self):
        filter_col_dd = ft.Dropdown(
            label="Столбец для поиска",
            value="all",
            width=230,
            dense=True,
            on_select=lambda _: refresh_orders(),
            options=[
                ft.dropdown.Option("all", "Все столбцы"),
                ft.dropdown.Option("order_id", "№ заказа"),
                ft.dropdown.Option("datetime", "Дата и время"),
                ft.dropdown.Option("client_car", "Клиент / Авто"),
                ft.dropdown.Option("services", "Услуги в заказе"),
                ft.dropdown.Option("mechanics", "Механики и статусы работ"),
                ft.dropdown.Option("price", "Сумма"),
                ft.dropdown.Option("status", "Статус заказа"),
            ],
        )
        search_query_field = ft.TextField(
            label="Поиск по таблице",
            hint_text="Введите значение для фильтрации...",
            width=280,
            dense=True,
            on_change=lambda _: refresh_orders(),
        )

        orders_table = ft.DataTable(
            data_row_min_height=56,
            data_row_max_height=160,
            columns=[
                ft.DataColumn(ft.Text("№")),
                ft.DataColumn(ft.Text("Дата и время")),
                ft.DataColumn(ft.Text("Клиент / Авто")),
                ft.DataColumn(ft.Text("Услуги в заказе")),
                ft.DataColumn(ft.Text("Механики и статусы работ")),
                ft.DataColumn(ft.Text("Сумма")),
                ft.DataColumn(ft.Text("Статус")),
                ft.DataColumn(ft.Text("Действия")),
            ],
            rows=[],
        )

        def refresh_orders(e=None):
            col_key = filter_col_dd.value or "all"
            query = (search_query_field.value or "").strip().lower()
            rows_data = self.db.get_all_orders()
            orders_table.rows.clear()

            for r in rows_data:
                oid = r["order_id"]
                dt_str = str(r["appointment_datetime"] or "")
                client_car_str = f"{r['client_name']}\n{r['brand_model']} ({r['license_plate']})"
                services_str = str(r["services_summary"] or "—")
                mechanics_str = str(r["mechanics_summary"] or "—")
                price_str = f"{r['total_price']:.0f} ₽"
                status_str = str(r["status"] or "")

                if query:
                    fields_map = {
                        "order_id": str(oid),
                        "datetime": dt_str.lower(),
                        "client_car": client_car_str.lower(),
                        "services": services_str.lower(),
                        "mechanics": mechanics_str.lower(),
                        "price": f"{r['total_price']:.0f} {price_str.lower()}",
                        "status": status_str.lower(),
                    }
                    if col_key == "all":
                        if not any(query in val for val in fields_map.values()):
                            continue
                    else:
                        if query not in fields_map.get(col_key, ""):
                            continue

                def make_export(order_id):
                    def handler(_):
                        try:
                            data = self.db.get_order_by_id(order_id)
                            path = self.exporter.export_work_order(data)
                            self.notify(f"Заказ-наряд №{order_id} сохранен: {path}")
                        except Exception as ex:
                            self.notify(f"Ошибка экспорта: {ex}", is_error=True)
                    return handler

                def make_complete(order_id):
                    def handler(_):
                        self.db.update_order_status(order_id, "Выполнен")
                        self.notify(f"Заказ №{order_id} полностью переведен в статус «Выполнен».")
                        refresh_orders()
                    return handler

                def make_delete(order_id):
                    def handler(_):
                        self.db.delete_order(order_id)
                        self.notify(f"Заказ №{order_id} удален.")
                        refresh_orders()
                    return handler

                orders_table.rows.append(
                    ft.DataRow(
                        cells=[
                            ft.DataCell(ft.Text(str(oid))),
                            ft.DataCell(ft.Text(dt_str)),
                            ft.DataCell(ft.Text(client_car_str)),
                            ft.DataCell(ft.Text(services_str, size=12)),
                            ft.DataCell(ft.Text(mechanics_str, size=12)),
                            ft.DataCell(ft.Text(price_str, weight=ft.FontWeight.BOLD)),
                            ft.DataCell(ft.Text(status_str, weight=ft.FontWeight.BOLD)),
                            ft.DataCell(
                                ft.Row(
                                    spacing=4,
                                    controls=[
                                        ft.IconButton(
                                            ft.Icons.DESCRIPTION,
                                            tooltip="Сформировать заказ-наряд (.docx)",
                                            icon_color=ft.Colors.BLUE_700,
                                            on_click=make_export(oid),
                                        ),
                                        ft.IconButton(
                                            ft.Icons.CHECK_CIRCLE,
                                            tooltip="Закрыть весь заказ как выполненный",
                                            icon_color=ft.Colors.GREEN_700,
                                            on_click=make_complete(oid),
                                        ),
                                        ft.IconButton(
                                            ft.Icons.DELETE,
                                            tooltip="Удалить заказ",
                                            icon_color=ft.Colors.RED_700,
                                            on_click=make_delete(oid),
                                        ),
                                    ],
                                )
                            ),
                        ]
                    )
                )
            self.page.update()

        def open_order_dialog(_):
            clients_cars = self.db.get_clients_with_cars()
            car_options = [
                ft.dropdown.Option(
                    key=str(r["car_id"]),
                    text=f"{r['brand_model']} ({r['license_plate']}) — {r['full_name']}",
                )
                for r in clients_cars
                if r["car_id"]
            ]

            services = self.db.get_all_services()
            services_map = {str(s["service_id"]): dict(s) for s in services}
            service_options = [
                ft.dropdown.Option(key=str(s["service_id"]), text=f"{s['service_name']} ({s['price']:.0f} ₽)")
                for s in services
            ]

            mechanics = self.db.get_mechanics()
            mechanics_map = {str(m["user_id"]): dict(m) for m in mechanics}
            mech_options = [ft.dropdown.Option(key="0", text="На биржу (свободный заказ)")] + [
                ft.dropdown.Option(key=str(m["user_id"]), text=f"{m['full_name']} ({m['specialization']})")
                for m in mechanics
            ]

            now_dt = datetime.now()
            selected_date = now_dt.date()
            selected_time = time(now_dt.hour, now_dt.minute)

            car_dd = ft.Dropdown(label="Автомобиль клиента *", options=car_options, width=420, dense=True)
            date_display = ft.TextField(
                label="Дата записи *",
                value=selected_date.strftime("%Y-%m-%d"),
                read_only=True,
                width=155,
                dense=True,
            )
            time_display = ft.TextField(
                label="Время *",
                value=selected_time.strftime("%H:%M"),
                read_only=True,
                width=115,
                dense=True,
            )

            def on_date_picked(e):
                nonlocal selected_date
                if e.control.value:
                    selected_date = e.control.value.date() if isinstance(e.control.value, datetime) else e.control.value
                    date_display.value = selected_date.strftime("%Y-%m-%d")
                    self.page.update()

            def on_time_picked(e):
                nonlocal selected_time
                if e.control.value:
                    selected_time = e.control.value
                    time_display.value = selected_time.strftime("%H:%M")
                    self.page.update()

            date_picker = ft.DatePicker(
                value=now_dt,
                first_date=datetime(2024, 1, 1),
                last_date=datetime(2030, 12, 31),
                confirm_text="Выбрать",
                cancel_text="Отмена",
                help_text="Выберите дату записи",
                on_change=on_date_picked,
            )
            time_picker = ft.TimePicker(
                value=selected_time,
                confirm_text="Выбрать",
                cancel_text="Отмена",
                help_text="Выберите время записи",
                on_change=on_time_picked,
            )

            service_dd = ft.Dropdown(label="Выберите услугу", options=service_options, width=310, dense=True)
            mech_dd = ft.Dropdown(label="Механик на эту услугу", options=mech_options, value="0", width=310, dense=True)

            selected_items = []
            draft_items_col = ft.Column(spacing=6, scroll=ft.ScrollMode.AUTO, height=160)
            draft_total_text = ft.Text("Итого по заказу: 0 ₽ (услуг: 0)", weight=ft.FontWeight.BOLD, size=14)

            def render_draft_items():
                draft_items_col.controls.clear()
                total = sum(i["price"] for i in selected_items)
                draft_total_text.value = f"Итого по заказу: {total:.0f} ₽ (услуг: {len(selected_items)})"

                if not selected_items:
                    draft_items_col.controls.append(
                        ft.Text(
                            "Список услуг пуст. Выберите услугу, механика и нажмите «+ Добавить услугу».",
                            color=ft.Colors.GREY_600,
                            size=13,
                        )
                    )
                else:
                    for idx, item in enumerate(selected_items):
                        def remove_item(_, i=idx):
                            selected_items.pop(i)
                            render_draft_items()
                            self.page.update()

                        draft_items_col.controls.append(
                            ft.Container(
                                bgcolor=ft.Colors.BLUE_GREY_50,
                                padding=ft.Padding.symmetric(horizontal=12, vertical=6),
                                border_radius=6,
                                content=ft.Row(
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                    controls=[
                                        ft.Text(
                                            f"{idx + 1}. {item['service_name']} ({item['price']:.0f} ₽)  →  {item['mechanic_label']}",
                                            size=13,
                                        ),
                                        ft.IconButton(
                                            ft.Icons.CLOSE,
                                            icon_size=18,
                                            tooltip="Убрать позицию",
                                            icon_color=ft.Colors.RED_700,
                                            on_click=remove_item,
                                        ),
                                    ],
                                ),
                            )
                        )

            def on_add_draft_item(_):
                if not service_dd.value:
                    self.notify("Выберите услугу из списка.", is_error=True)
                    return

                srv = services_map[service_dd.value]
                mech_key = mech_dd.value or "0"
                if mech_key == "0":
                    mech_id = None
                    mech_label = "Свободный заказ (на биржу)"
                else:
                    mech_id = int(mech_key)
                    m_obj = mechanics_map[mech_key]
                    mech_label = f"{m_obj['full_name']} ({m_obj['specialization']})"

                selected_items.append({
                    "service_id": srv["service_id"],
                    "service_name": srv["service_name"],
                    "price": srv["price"],
                    "mechanic_id": mech_id,
                    "mechanic_label": mech_label,
                })
                service_dd.value = None
                mech_dd.value = "0"
                render_draft_items()
                self.page.update()

            render_draft_items()

            def close_dialog(_=None):
                order_dialog.open = False
                self.page.update()

            def on_save_order(_):
                if not car_dd.value:
                    self.notify("Ошибка: выберите автомобиль клиента.", is_error=True)
                    return
                if not selected_items:
                    self.notify("Ошибка: добавьте хотя бы одну услугу в список заказа.", is_error=True)
                    return

                dt_val = f"{selected_date.strftime('%Y-%m-%d')} {selected_time.strftime('%H:%M')}"
                try:
                    self.db.add_order(
                        car_id=int(car_dd.value),
                        manager_id=self.current_user["user_id"],
                        appointment_datetime=dt_val,
                        items=selected_items,
                    )
                    close_dialog()
                    self.notify("Заказ-наряд со всеми услугами успешно создан!")
                    refresh_orders()
                except ValueError as ve:
                    self.notify(f"Конфликт расписания: {ve}", is_error=True)
                except Exception as ex:
                    self.notify(f"Ошибка сохранения: {ex}", is_error=True)

            order_dialog = ft.AlertDialog(
                modal=True,
                title=ft.Text("Оформление заказа на автомобиль", weight=ft.FontWeight.BOLD),
                content=ft.Container(
                    width=820,
                    content=ft.Column(
                        tight=True,
                        spacing=12,
                        controls=[
                            ft.Row(
                                wrap=True,
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                controls=[
                                    car_dd,
                                    date_display,
                                    ft.IconButton(
                                        ft.Icons.CALENDAR_MONTH,
                                        tooltip="Выбрать дату в мини-календаре",
                                        icon_color=ft.Colors.BLUE_GREY_700,
                                        on_click=lambda _: self.page.show_dialog(date_picker),
                                    ),
                                    time_display,
                                    ft.IconButton(
                                        ft.Icons.ACCESS_TIME,
                                        tooltip="Выбрать время",
                                        icon_color=ft.Colors.BLUE_GREY_700,
                                        on_click=lambda _: self.page.show_dialog(time_picker),
                                    ),
                                ],
                            ),
                            ft.Divider(height=1),
                            ft.Row(
                                wrap=True,
                                controls=[
                                    service_dd,
                                    mech_dd,
                                    ft.FilledTonalButton(
                                        "+ Добавить услугу",
                                        icon=ft.Icons.PLAYLIST_ADD,
                                        on_click=on_add_draft_item,
                                    ),
                                ],
                            ),
                            draft_items_col,
                            ft.Divider(height=1),
                            draft_total_text,
                        ],
                    ),
                ),
                actions=[
                    ft.TextButton("Отмена", on_click=close_dialog),
                    ft.FilledButton("Сохранить заказ-наряд", icon=ft.Icons.SAVE, on_click=on_save_order),
                ],
                actions_alignment=ft.MainAxisAlignment.END,
            )

            self.page.show_dialog(order_dialog)

        refresh_orders()

        return ft.Column(
            scroll=ft.ScrollMode.AUTO,
            spacing=15,
            controls=[
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Text("Календарь записей и заказ-наряды", size=22, weight=ft.FontWeight.BOLD),
                        ft.FilledButton(
                            "Оформить заказ",
                            icon=ft.Icons.ADD_CIRCLE_OUTLINE,
                            height=42,
                            on_click=open_order_dialog,
                        ),
                    ],
                ),
                ft.Row(
                    wrap=True,
                    controls=[
                        filter_col_dd,
                        search_query_field,
                        ft.TextButton(
                            "Сбросить фильтр",
                            icon=ft.Icons.CLEAR,
                            on_click=lambda _: (
                                setattr(filter_col_dd, "value", "all"),
                                setattr(search_query_field, "value", ""),
                                refresh_orders(),
                            ),
                        ),
                    ],
                ),
                ft.Container(content=orders_table, border=ft.Border.all(1, ft.Colors.GREY_300), border_radius=8),
            ],
        )

    # =========================================================================
    # 4. ВКЛАДКА «КЛИЕНТЫ И АВТОМОБИЛИ»
    # =========================================================================
    def build_clients_tab(self):
        filter_col_dd = ft.Dropdown(
            label="Столбец для поиска",
            value="all",
            width=230,
            dense=True,
            on_select=lambda _: refresh_table(),
            options=[
                ft.dropdown.Option("all", "Все столбцы"),
                ft.dropdown.Option("client_id", "ID клиента"),
                ft.dropdown.Option("last_name", "Фамилия"),
                ft.dropdown.Option("first_name", "Имя"),
                ft.dropdown.Option("patronymic", "Отчество"),
                ft.dropdown.Option("phone", "Телефон"),
                ft.dropdown.Option("cars", "Автомобиль / Госномер / VIN"),
            ],
        )
        search_query_field = ft.TextField(
            label="Поиск по справочнику",
            hint_text="Введите значение для фильтрации...",
            width=280,
            dense=True,
            on_change=lambda _: refresh_table(),
        )

        table = ft.DataTable(
            data_row_min_height=56,
            data_row_max_height=280,
            columns=[
                ft.DataColumn(ft.Text("ID кл.")),
                ft.DataColumn(ft.Text("ФИО клиента")),
                ft.DataColumn(ft.Text("Телефон")),
                ft.DataColumn(ft.Text("Автомобили клиента (Марка, Госномер, VIN)")),
                ft.DataColumn(ft.Text("Действия")),
            ],
            rows=[],
        )

        def open_client_dialog(client_data: dict = None):
            is_edit = client_data is not None
            last_name_f = ft.TextField(
                label="Фамилия *",
                value=client_data["last_name"] if is_edit else "",
                width=220,
                dense=True,
            )
            first_name_f = ft.TextField(
                label="Имя *",
                value=client_data["first_name"] if is_edit else "",
                width=220,
                dense=True,
            )
            patronymic_f = ft.TextField(
                label="Отчество",
                value=client_data["patronymic"] if is_edit else "",
                width=220,
                dense=True,
            )
            phone_f = ft.TextField(
                label="Телефон (+7...) *",
                value=client_data["phone"] if is_edit else "",
                width=220,
                dense=True,
            )

            def close_dlg(_=None):
                dlg.open = False
                self.page.update()

            def save_client(_):
                ln = (last_name_f.value or "").strip()
                fn = (first_name_f.value or "").strip()
                pt = (patronymic_f.value or "").strip()
                ph = (phone_f.value or "").strip()

                if not ln or not fn or not ph:
                    self.notify("Ошибка: заполните Фамилию, Имя и Телефон клиента.", is_error=True)
                    return
                if not re.match(r"^\+?\d{10,15}$", ph):
                    self.notify("Ошибка: введите корректный номер телефона (10–15 цифр, например +79991234567).", is_error=True)
                    return

                try:
                    with self.db._get_connection() as conn:
                        if is_edit:
                            conn.execute(
                                """UPDATE Clients 
                                   SET last_name = ?, first_name = ?, patronymic = ?, phone = ? 
                                   WHERE client_id = ?""",
                                (ln, fn, pt, ph, client_data["client_id"]),
                            )
                        else:
                            conn.execute(
                                "INSERT INTO Clients (last_name, first_name, patronymic, phone) VALUES (?, ?, ?, ?)",
                                (ln, fn, pt, ph),
                            )
                    close_dlg()
                    self.notify("Данные клиента обновлены!" if is_edit else "Новый клиент добавлен!")
                    refresh_table()
                except Exception as ex:
                    self.notify(f"Ошибка БД (возможно, такой телефон уже есть): {ex}", is_error=True)

            dlg = ft.AlertDialog(
                modal=True,
                title=ft.Text("Редактировать данные клиента" if is_edit else "Добавить нового клиента", weight=ft.FontWeight.BOLD),
                content=ft.Container(
                    width=500,
                    content=ft.Column(
                        tight=True,
                        spacing=12,
                        controls=[
                            ft.Row(wrap=True, controls=[last_name_f, first_name_f]),
                            ft.Row(wrap=True, controls=[patronymic_f, phone_f]),
                        ],
                    ),
                ),
                actions=[
                    ft.TextButton("Отмена", on_click=close_dlg),
                    ft.FilledButton("Сохранить", icon=ft.Icons.SAVE, on_click=save_client),
                ],
                actions_alignment=ft.MainAxisAlignment.END,
            )
            self.page.show_dialog(dlg)

        def open_car_dialog(car_data: dict = None, preselected_client_id: int = None):
            is_edit = car_data is not None
            clients = self.db.get_all_clients()
            if not clients:
                self.notify("Сначала добавьте хотя бы одного клиента!", is_error=True)
                return

            owner_options = [
                ft.dropdown.Option(
                    key=str(c["client_id"]),
                    text=f"{c['last_name']} {c['first_name']} {c['patronymic']} ({c['phone']})".strip(),
                )
                for c in clients
            ]

            initial_owner = None
            if is_edit:
                initial_owner = str(car_data["client_id"])
            elif preselected_client_id is not None:
                initial_owner = str(preselected_client_id)

            owner_dd = ft.Dropdown(
                label="Владелец (клиент) *",
                options=owner_options,
                value=initial_owner,
                width=460,
                dense=True,
            )
            car_f = ft.TextField(
                label="Марка и модель *",
                value=car_data["brand_model"] if is_edit else "",
                width=225,
                dense=True,
            )
            plate_f = ft.TextField(
                label="Госномер *",
                value=car_data["license_plate"] if is_edit else "",
                width=225,
                dense=True,
            )
            vin_f = ft.TextField(
                label="VIN (17 символов)",
                value=(car_data["vin"] or "") if is_edit else "",
                width=460,
                dense=True,
            )

            def close_dlg(_=None):
                dlg.open = False
                self.page.update()

            def save_car(_):
                if not owner_dd.value:
                    self.notify("Ошибка: выберите владельца автомобиля из списка.", is_error=True)
                    return
                car_val = (car_f.value or "").strip()
                plate_val = (plate_f.value or "").strip().upper()
                vin_val = (vin_f.value or "").strip().upper()

                if not car_val or not plate_val:
                    self.notify("Ошибка: укажите марку/модель и госномер автомобиля.", is_error=True)
                    return
                if vin_val and len(vin_val) != 17:
                    self.notify("Ошибка: VIN-код должен содержать ровно 17 символов.", is_error=True)
                    return

                try:
                    with self.db._get_connection() as conn:
                        if is_edit:
                            conn.execute(
                                """UPDATE Cars 
                                   SET client_id = ?, brand_model = ?, license_plate = ?, vin = ? 
                                   WHERE car_id = ?""",
                                (int(owner_dd.value), car_val, plate_val, vin_val or None, car_data["car_id"]),
                            )
                        else:
                            conn.execute(
                                "INSERT INTO Cars (client_id, brand_model, license_plate, vin) VALUES (?, ?, ?, ?)",
                                (int(owner_dd.value), car_val, plate_val, vin_val or None),
                            )
                    close_dlg()
                    self.notify("Данные автомобиля обновлены!" if is_edit else "Автомобиль привязан к клиенту!")
                    refresh_table()
                except Exception as ex:
                    self.notify(f"Ошибка БД (дубликат госномера или VIN): {ex}", is_error=True)

            dlg = ft.AlertDialog(
                modal=True,
                title=ft.Text("Редактировать автомобиль" if is_edit else "Добавить автомобиль клиенту", weight=ft.FontWeight.BOLD),
                content=ft.Container(
                    width=500,
                    content=ft.Column(
                        tight=True,
                        spacing=12,
                        controls=[
                            owner_dd,
                            ft.Row(wrap=True, controls=[car_f, plate_f]),
                            vin_f,
                        ],
                    ),
                ),
                actions=[
                    ft.TextButton("Отмена", on_click=close_dlg),
                    ft.FilledButton("Сохранить", icon=ft.Icons.SAVE, on_click=save_car),
                ],
                actions_alignment=ft.MainAxisAlignment.END,
            )
            self.page.show_dialog(dlg)

        def refresh_table(e=None):
            col_key = filter_col_dd.value or "all"
            query = (search_query_field.value or "").strip().lower()
            raw_rows = self.db.get_clients_with_cars()

            grouped = {}
            for r in raw_rows:
                cid = r["client_id"]
                if cid not in grouped:
                    grouped[cid] = {
                        "client_id": cid,
                        "last_name": r["last_name"],
                        "first_name": r["first_name"],
                        "patronymic": r["patronymic"] or "",
                        "full_name": r["full_name"],
                        "phone": r["phone"],
                        "cars": [],
                    }
                if r["car_id"]:
                    grouped[cid]["cars"].append({
                        "car_id": r["car_id"],
                        "client_id": cid,
                        "brand_model": r["brand_model"],
                        "license_plate": r["license_plate"],
                        "vin": r["vin"],
                    })

            table.rows.clear()
            for client in grouped.values():
                cid = client["client_id"]
                cars_text_blob = " ".join(
                    f"{c['brand_model']} {c['license_plate']} {c['vin'] or ''}" for c in client["cars"]
                ).lower()

                if query:
                    fields_map = {
                        "client_id": str(cid),
                        "last_name": client["last_name"].lower(),
                        "first_name": client["first_name"].lower(),
                        "patronymic": client["patronymic"].lower(),
                        "phone": client["phone"].lower(),
                        "cars": cars_text_blob,
                    }
                    if col_key == "all":
                        if not any(query in val for val in fields_map.values()):
                            continue
                    else:
                        if query not in fields_map.get(col_key, ""):
                            continue

                if not client["cars"]:
                    cars_widget = ft.Text("Нет привязанных автомобилей", color=ft.Colors.GREY_600, size=13)
                else:
                    car_items_ui = []
                    for car in client["cars"]:
                        car_id = car["car_id"]
                        vin_label = f" | VIN: {car['vin']}" if car["vin"] else ""

                        def make_edit_car(c_obj):
                            return lambda _: open_car_dialog(car_data=c_obj)

                        def make_del_car(c_id, c_name):
                            def handler(_):
                                self.db.delete_car(c_id)
                                self.notify(f"Автомобиль {c_name} удален.")
                                refresh_table()
                            return handler

                        car_items_ui.append(
                            ft.Container(
                                bgcolor=ft.Colors.BLUE_GREY_50,
                                padding=ft.Padding.symmetric(horizontal=10, vertical=4),
                                border_radius=6,
                                content=ft.Row(
                                    spacing=6,
                                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                    controls=[
                                        ft.Text(
                                            f"• {car['brand_model']} ({car['license_plate']}){vin_label}",
                                            size=13,
                                        ),
                                        ft.IconButton(
                                            ft.Icons.EDIT,
                                            icon_size=18,
                                            width=30,
                                            height=30,
                                            padding=0,
                                            tooltip="Редактировать этот автомобиль",
                                            icon_color=ft.Colors.BLUE_700,
                                            on_click=make_edit_car(car),
                                        ),
                                        ft.IconButton(
                                            ft.Icons.DELETE,
                                            icon_size=18,
                                            width=30,
                                            height=30,
                                            padding=0,
                                            tooltip="Удалить только этот автомобиль",
                                            icon_color=ft.Colors.RED_700,
                                            on_click=make_del_car(car_id, f"{car['brand_model']} ({car['license_plate']})"),
                                        ),
                                    ],
                                ),
                            )
                        )
                    cars_widget = ft.Column(spacing=4, tight=True, controls=car_items_ui)

                def make_edit_client(cl_obj):
                    return lambda _: open_client_dialog(client_data=cl_obj)

                def make_add_car_for_client(cl_id):
                    return lambda _: open_car_dialog(preselected_client_id=cl_id)

                def make_del_client(cl_id, cl_name):
                    def handler(_):
                        self.db.delete_client(cl_id)
                        self.notify(f"Клиент {cl_name} и все его автомобили удалены.")
                        refresh_table()
                    return handler

                table.rows.append(
                    ft.DataRow(
                        cells=[
                            ft.DataCell(ft.Text(str(cid))),
                            ft.DataCell(ft.Text(client["full_name"], weight=ft.FontWeight.BOLD)),
                            ft.DataCell(ft.Text(client["phone"])),
                            ft.DataCell(cars_widget),
                            ft.DataCell(
                                ft.Row(
                                    spacing=2,
                                    controls=[
                                        ft.IconButton(
                                            ft.Icons.DIRECTIONS_CAR,
                                            tooltip="Добавить автомобиль этому клиенту",
                                            icon_color=ft.Colors.GREEN_700,
                                            on_click=make_add_car_for_client(cid),
                                        ),
                                        ft.IconButton(
                                            ft.Icons.EDIT_NOTE,
                                            tooltip="Редактировать данные клиента",
                                            icon_color=ft.Colors.BLUE_700,
                                            on_click=make_edit_client(client),
                                        ),
                                        ft.IconButton(
                                            ft.Icons.PERSON_REMOVE,
                                            tooltip="Удалить клиента и все его авто",
                                            icon_color=ft.Colors.RED_700,
                                            on_click=make_del_client(cid, client["full_name"]),
                                        ),
                                    ],
                                )
                            ),
                        ]
                    )
                )
            self.page.update()

        refresh_table()

        return ft.Column(
            scroll=ft.ScrollMode.AUTO,
            spacing=15,
            controls=[
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Text("Справочник клиентов и автомобилей", size=22, weight=ft.FontWeight.BOLD),
                        ft.Row(
                            spacing=10,
                            controls=[
                                ft.FilledButton(
                                    "Добавить клиента",
                                    icon=ft.Icons.PERSON_ADD,
                                    height=42,
                                    on_click=lambda _: open_client_dialog(),
                                ),
                                ft.FilledTonalButton(
                                    "Добавить машину",
                                    icon=ft.Icons.DIRECTIONS_CAR,
                                    height=42,
                                    on_click=lambda _: open_car_dialog(),
                                ),
                            ],
                        ),
                    ],
                ),
                ft.Row(
                    wrap=True,
                    controls=[
                        filter_col_dd,
                        search_query_field,
                        ft.TextButton(
                            "Сбросить фильтр",
                            icon=ft.Icons.CLEAR,
                            on_click=lambda _: (
                                setattr(filter_col_dd, "value", "all"),
                                setattr(search_query_field, "value", ""),
                                refresh_table(),
                            ),
                        ),
                    ],
                ),
                ft.Container(content=table, border=ft.Border.all(1, ft.Colors.GREY_300), border_radius=8),
            ],
        )

    # =========================================================================
    # 5. ВКЛАДКА «УСЛУГИ (ПРАЙС-ЛИСТ)»
    # =========================================================================
    def build_services_tab(self):
        srv_name = ft.TextField(label="Наименование услуги", width=350, dense=True)
        srv_price = ft.TextField(label="Стоимость (руб.)", width=180, dense=True)
        is_admin = self.current_user["role"] == "admin"

        columns = [
            ft.DataColumn(ft.Text("ID")),
            ft.DataColumn(ft.Text("Наименование услуги")),
            ft.DataColumn(ft.Text("Стоимость")),
        ]
        if is_admin:
            columns.append(ft.DataColumn(ft.Text("Действия")))

        table = ft.DataTable(columns=columns, rows=[])

        def refresh():
            table.rows.clear()
            for s in self.db.get_all_services():
                sid = s["service_id"]
                cells = [
                    ft.DataCell(ft.Text(str(sid))),
                    ft.DataCell(ft.Text(s["service_name"])),
                    ft.DataCell(ft.Text(f"{s['price']:.2f} ₽")),
                ]
                if is_admin:
                    cells.append(
                        ft.DataCell(
                            ft.IconButton(
                                ft.Icons.DELETE,
                                tooltip="Удалить услугу",
                                icon_color=ft.Colors.RED_700,
                                on_click=lambda _, x=sid: (self.db.delete_service(x), self.notify("Услуга удалена"), refresh()),
                            )
                        )
                    )
                table.rows.append(ft.DataRow(cells=cells))
            self.page.update()

        def on_add(e):
            if not is_admin:
                return
            name_val = (srv_name.value or "").strip()
            if not name_val:
                self.notify("Ошибка: введите название услуги.", is_error=True)
                return
            try:
                price_val = float((srv_price.value or "").replace(",", "."))
                if price_val <= 0:
                    raise ValueError
            except ValueError:
                self.notify("Ошибка: стоимость должна быть положительным числом больше нуля.", is_error=True)
                return

            self.db.add_service(name_val, price_val)
            srv_name.value = ""
            srv_price.value = ""
            self.notify("Услуга добавлена в прайс-лист!")
            refresh()

        refresh()
        controls = [ft.Text("Прайс-лист услуг автосервиса", size=22, weight=ft.FontWeight.BOLD)]
        if is_admin:
            controls.append(
                ft.Row(controls=[srv_name, srv_price, ft.FilledButton("Добавить услугу", icon=ft.Icons.ADD, on_click=on_add)])
            )
        controls.append(ft.Container(content=table, border=ft.Border.all(1, ft.Colors.GREY_300), border_radius=8))
        return ft.Column(scroll=ft.ScrollMode.AUTO, spacing=15, controls=controls)

    # =========================================================================
    # 6. ИНТЕРФЕЙС МЕХАНИКА: БИРЖА СВОБОДНЫХ ЗАКАЗОВ И ЛИЧНЫЙ ГРАФИК
    # =========================================================================
    def build_free_orders_tab(self):
        cards_col = ft.Column(spacing=10)

        def refresh():
            cards_col.controls.clear()
            free = self.db.get_free_orders()
            if not free:
                cards_col.controls.append(ft.Text("Свободных позиций в заказах пока нет.", color=ft.Colors.GREY_600))
            for o in free:
                item_id = o["item_id"]
                oid = o["order_id"]

                def take_order(_, iid=item_id, order_num=oid):
                    ok = self.db.assign_mechanic(iid, self.current_user["user_id"])
                    if ok:
                        self.notify(f"Вы приняли работу по заказу №{order_num}!")
                    else:
                        self.notify("Эту работу уже принял другой мастер!", is_error=True)
                    refresh()

                cards_col.controls.append(
                    ft.Card(
                        content=ft.Container(
                            padding=15,
                            content=ft.Row(
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                controls=[
                                    ft.Column(
                                        spacing=4,
                                        controls=[
                                            ft.Text(f"Заказ №{oid} | {o['appointment_datetime']}", weight=ft.FontWeight.BOLD, size=16),
                                            ft.Text(f"Авто: {o['brand_model']} ({o['license_plate']})"),
                                            ft.Text(f"Услуга: {o['service_name']} — {o['price']:.0f} ₽"),
                                        ],
                                    ),
                                    ft.FilledButton("Взять в работу", icon=ft.Icons.HANDYMAN, on_click=take_order),
                                ],
                            ),
                        )
                    )
                )
            self.page.update()

        refresh()
        return ft.Column(
            scroll=ft.ScrollMode.AUTO,
            spacing=15,
            controls=[
                ft.Text("Биржа свободных работ", size=22, weight=ft.FontWeight.BOLD),
                ft.Text("Выберите свободную услугу из заказ-наряда, чтобы закрепить её за собой:"),
                cards_col,
            ],
        )

    def build_my_orders_tab(self):
        cards_col = ft.Column(spacing=10)

        def refresh():
            cards_col.controls.clear()
            my = self.db.get_mechanic_orders(self.current_user["user_id"])
            if not my:
                cards_col.controls.append(ft.Text("У вас пока нет назначенных работ.", color=ft.Colors.GREY_600))
            for o in my:
                item_id = o["item_id"]
                oid = o["order_id"]
                is_done = o["item_status"] == "Выполнен"

                def finish_order(_, iid=item_id, order_num=oid):
                    self.db.complete_order_item(iid)
                    self.notify(f"Работа по заказу №{order_num} завершена!")
                    refresh()

                cards_col.controls.append(
                    ft.Card(
                        content=ft.Container(
                            padding=15,
                            content=ft.Row(
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                controls=[
                                    ft.Column(
                                        spacing=4,
                                        controls=[
                                            ft.Text(f"Заказ №{oid} | {o['appointment_datetime']} [{o['item_status']}]", weight=ft.FontWeight.BOLD),
                                            ft.Text(f"Авто: {o['brand_model']} ({o['license_plate']})"),
                                            ft.Text(f"Ваша работа: {o['service_name']}"),
                                        ],
                                    ),
                                    ft.FilledTonalButton(
                                        "Завершить работу" if not is_done else "Выполнено",
                                        icon=ft.Icons.CHECK,
                                        disabled=is_done,
                                        on_click=finish_order,
                                    ),
                                ],
                            ),
                        )
                    )
                )
            self.page.update()

        refresh()
        return ft.Column(
            scroll=ft.ScrollMode.AUTO,
            spacing=15,
            controls=[ft.Text("Мой график работ", size=22, weight=ft.FontWeight.BOLD), cards_col],
        )

    # =========================================================================
    # 7. УПРАВЛЕНИЕ СОТРУДНИКАМИ И СТАТИСТИКА (ДЛЯ АДМИНИСТРАТОРА)
    # =========================================================================
    def build_users_tab(self):
        role_labels = {
            "mechanic": "Механик",
            "manager": "Менеджер",
            "admin": "Администратор",
        }

        filter_col_dd = ft.Dropdown(
            label="Столбец для поиска",
            value="all",
            width=230,
            dense=True,
            on_select=lambda _: refresh(),
            options=[
                ft.dropdown.Option("all", "Все столбцы"),
                ft.dropdown.Option("user_id", "ID"),
                ft.dropdown.Option("last_name", "Фамилия"),
                ft.dropdown.Option("first_name", "Имя"),
                ft.dropdown.Option("patronymic", "Отчество"),
                ft.dropdown.Option("login", "Логин"),
                ft.dropdown.Option("role", "Роль"),
                ft.dropdown.Option("specialization", "Специализация"),
            ],
        )
        search_query_field = ft.TextField(
            label="Поиск по сотрудникам",
            hint_text="Введите значение для фильтрации...",
            width=280,
            dense=True,
            on_change=lambda _: refresh(),
        )

        table = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("ID")),
                ft.DataColumn(ft.Text("Фамилия")),
                ft.DataColumn(ft.Text("Имя")),
                ft.DataColumn(ft.Text("Отчество")),
                ft.DataColumn(ft.Text("Логин")),
                ft.DataColumn(ft.Text("Роль")),
                ft.DataColumn(ft.Text("Специализация")),
                ft.DataColumn(ft.Text("Действия")),
            ],
            rows=[],
        )

        def open_add_user_dialog(_):
            last_name_f = ft.TextField(label="Фамилия *", width=220, dense=True)
            first_name_f = ft.TextField(label="Имя *", width=220, dense=True)
            patronymic_f = ft.TextField(label="Отчество", width=220, dense=True)
            login_f = ft.TextField(label="Логин *", width=220, dense=True)
            pwd_f = ft.TextField(
                label="Пароль *",
                password=True,
                can_reveal_password=True,
                width=220,
                dense=True,
            )

            spec_f = ft.TextField(
                label="Специализация механика *",
                hint_text="Например: Моторист, Автоэлектрик",
                width=450,
                dense=True,
                visible=True,
            )

            spec_container = ft.Container(
                visible=True,
                content=spec_f,
            )

            def on_role_change(e):
                selected_role = e.control.value or role_dd.value
                is_mech = selected_role == "mechanic"
                spec_container.visible = is_mech
                spec_f.visible = is_mech
                if not is_mech:
                    spec_f.value = ""
                dlg.update()

            role_dd = ft.Dropdown(
                label="Роль *",
                width=220,
                dense=True,
                value="mechanic",
                on_select=on_role_change,
                options=[
                    ft.dropdown.Option("mechanic", "Механик"),
                    ft.dropdown.Option("manager", "Менеджер"),
                    ft.dropdown.Option("admin", "Администратор"),
                ],
            )

            def close_dlg(_=None):
                dlg.open = False
                self.page.update()

            def on_save_user(_):
                ln = (last_name_f.value or "").strip()
                fn = (first_name_f.value or "").strip()
                pt = (patronymic_f.value or "").strip()
                login_val = (login_f.value or "").strip()
                pwd_val = (pwd_f.value or "").strip()
                role_val = role_dd.value or "mechanic"

                if not ln or not fn or not login_val or not pwd_val:
                    self.notify("Ошибка: заполните Фамилию, Имя, Логин и Пароль сотрудника.", is_error=True)
                    return

                full_name_val = " ".join(part for part in (ln, fn, pt) if part)
                if role_val == "mechanic":
                    spec_val = (spec_f.value or "").strip() or "—"
                else:
                    spec_val = "—"

                try:
                    self.db.add_user(full_name_val, login_val, pwd_val, role_val, spec_val)
                    close_dlg()
                    self.notify("Сотрудник успешно добавлен в систему!")
                    refresh()
                except Exception as ex:
                    self.notify(f"Ошибка (возможно, такой логин уже занят): {ex}", is_error=True)

            dlg = ft.AlertDialog(
                modal=True,
                title=ft.Text("Добавить нового сотрудника", weight=ft.FontWeight.BOLD),
                content=ft.Container(
                    width=500,
                    content=ft.Column(
                        tight=True,
                        spacing=12,
                        controls=[
                            ft.Row(wrap=True, controls=[last_name_f, first_name_f]),
                            ft.Row(wrap=True, controls=[patronymic_f, role_dd]),
                            ft.Row(wrap=True, controls=[login_f, pwd_f]),
                            spec_container,
                        ],
                    ),
                ),
                actions=[
                    ft.TextButton("Отмена", on_click=close_dlg),
                    ft.FilledButton("Сохранить сотрудника", icon=ft.Icons.SAVE, on_click=on_save_user),
                ],
                actions_alignment=ft.MainAxisAlignment.END,
            )
            self.page.show_dialog(dlg)

        def refresh():
            col_key = filter_col_dd.value or "all"
            query = (search_query_field.value or "").strip().lower()
            table.rows.clear()

            for u in self.db.get_all_users():
                uid = u["user_id"]
                parts = (u["full_name"] or "").strip().split()
                last_name = parts[0] if len(parts) >= 1 else ""
                first_name = parts[1] if len(parts) >= 2 else ""
                patronymic = " ".join(parts[2:]) if len(parts) >= 3 else "—"
                login_str = str(u["login"] or "")
                raw_role = str(u["role"] or "")
                role_rus = role_labels.get(raw_role, raw_role)
                spec_str = str(u["specialization"] or "—") if raw_role == "mechanic" else "—"

                if query:
                    fields_map = {
                        "user_id": str(uid),
                        "last_name": last_name.lower(),
                        "first_name": first_name.lower(),
                        "patronymic": patronymic.lower(),
                        "login": login_str.lower(),
                        "role": f"{raw_role.lower()} {role_rus.lower()}",
                        "specialization": spec_str.lower(),
                    }
                    if col_key == "all":
                        if not any(query in val for val in fields_map.values()):
                            continue
                    else:
                        if query not in fields_map.get(col_key, ""):
                            continue

                is_self = uid == self.current_user["user_id"]

                def make_delete_user(user_id, user_fio):
                    def handler(_):
                        try:
                            self.db.delete_user(user_id)
                            self.notify(f"Сотрудник {user_fio} удален.")
                            refresh()
                        except Exception as ex:
                            self.notify(f"Невозможно удалить сотрудника (есть привязанные заказы): {ex}", is_error=True)
                    return handler

                table.rows.append(
                    ft.DataRow(
                        cells=[
                            ft.DataCell(ft.Text(str(uid))),
                            ft.DataCell(ft.Text(last_name, weight=ft.FontWeight.BOLD)),
                            ft.DataCell(ft.Text(first_name)),
                            ft.DataCell(ft.Text(patronymic)),
                            ft.DataCell(ft.Text(login_str)),
                            ft.DataCell(ft.Text(role_rus)),
                            ft.DataCell(ft.Text(spec_str)),
                            ft.DataCell(
                                ft.IconButton(
                                    ft.Icons.DELETE,
                                    tooltip="Нельзя удалить текущую учетную запись" if is_self else "Удалить сотрудника",
                                    icon_color=ft.Colors.GREY_400 if is_self else ft.Colors.RED_700,
                                    disabled=is_self,
                                    on_click=make_delete_user(uid, u["full_name"]),
                                )
                            ),
                        ]
                    )
                )
            self.page.update()

        refresh()
        return ft.Column(
            scroll=ft.ScrollMode.AUTO,
            spacing=15,
            controls=[
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Text("Управление сотрудниками", size=22, weight=ft.FontWeight.BOLD),
                        ft.FilledButton(
                            "Добавить сотрудника",
                            icon=ft.Icons.PERSON_ADD,
                            height=42,
                            on_click=open_add_user_dialog,
                        ),
                    ],
                ),
                ft.Row(
                    wrap=True,
                    controls=[
                        filter_col_dd,
                        search_query_field,
                        ft.TextButton(
                            "Сбросить фильтр",
                            icon=ft.Icons.CLEAR,
                            on_click=lambda _: (
                                setattr(filter_col_dd, "value", "all"),
                                setattr(search_query_field, "value", ""),
                                refresh(),
                            ),
                        ),
                    ],
                ),
                ft.Container(content=table, border=ft.Border.all(1, ft.Colors.GREY_300), border_radius=8),
            ],
        )

    def build_stats_tab(self):
        stats = self.db.get_statistics()

        def stat_card(title: str, value: str, icon, color):
            return ft.Card(
                elevation=3,
                content=ft.Container(
                    padding=20,
                    width=240,
                    content=ft.Column(
                        spacing=8,
                        controls=[
                            ft.Icon(icon, size=34, color=color),
                            ft.Text(title, color=ft.Colors.GREY_700, size=14),
                            ft.Text(value, size=24, weight=ft.FontWeight.BOLD),
                        ],
                    ),
                ),
            )

        return ft.Column(
            spacing=20,
            controls=[
                ft.Text("Сводная статистика по выполненным услугам", size=22, weight=ft.FontWeight.BOLD),
                ft.Row(
                    wrap=True,
                    spacing=20,
                    controls=[
                        stat_card("Выполнено заказов", f"{stats['total_completed']} шт.", ft.Icons.CHECK_CIRCLE, ft.Colors.GREEN_700),
                        stat_card("Средний чек", f"{stats['avg_price']:.2f} ₽", ft.Icons.ANALYTICS, ft.Colors.BLUE_700),
                        stat_card("Минимальная цена", f"{stats['min_price']:.2f} ₽", ft.Icons.ARROW_DOWNWARD, ft.Colors.ORANGE_700),
                        stat_card("Максимальная цена", f"{stats['max_price']:.2f} ₽", ft.Icons.ARROW_UPWARD, ft.Colors.PURPLE_700),
                    ],
                ),
            ],
        )
