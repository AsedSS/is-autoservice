import sqlite3
import hashlib


class DatabaseManager:
    def __init__(self, db_path="autoservice.db"):
        self.db_path = db_path
        self.create_tables()
        self.seed_data()

    def _get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.row_factory = sqlite3.Row
        return conn

    def create_tables(self):
        with self._get_connection() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS Users (
                    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    full_name TEXT NOT NULL,
                    login TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    role TEXT NOT NULL CHECK(role IN ('admin', 'manager', 'mechanic')),
                    specialization TEXT DEFAULT '—'
                );

                CREATE TABLE IF NOT EXISTS Clients (
                    client_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    last_name TEXT NOT NULL,
                    first_name TEXT NOT NULL,
                    patronymic TEXT DEFAULT '',
                    phone TEXT UNIQUE NOT NULL
                );

                CREATE TABLE IF NOT EXISTS Cars (
                    car_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    client_id INTEGER NOT NULL,
                    brand_model TEXT NOT NULL,
                    license_plate TEXT UNIQUE NOT NULL,
                    vin TEXT UNIQUE,
                    FOREIGN KEY (client_id) REFERENCES Clients(client_id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS Services (
                    service_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    service_name TEXT NOT NULL,
                    price REAL NOT NULL CHECK(price > 0)
                );

                CREATE TABLE IF NOT EXISTS Orders (
                    order_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    car_id INTEGER NOT NULL,
                    manager_id INTEGER NOT NULL,
                    appointment_datetime TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'Ожидает',
                    FOREIGN KEY (car_id) REFERENCES Cars(car_id) ON DELETE CASCADE,
                    FOREIGN KEY (manager_id) REFERENCES Users(user_id)
                );

                CREATE TABLE IF NOT EXISTS Order_Services (
                    item_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    order_id INTEGER NOT NULL,
                    service_id INTEGER NOT NULL,
                    mechanic_id INTEGER NULL,
                    item_status TEXT NOT NULL DEFAULT 'Ожидает',
                    FOREIGN KEY (order_id) REFERENCES Orders(order_id) ON DELETE CASCADE,
                    FOREIGN KEY (service_id) REFERENCES Services(service_id),
                    FOREIGN KEY (mechanic_id) REFERENCES Users(user_id)
                );
            """)

    def _hash_password(self, password: str) -> str:
        return hashlib.sha256(password.encode("utf-8")).hexdigest()

    def seed_data(self):
        with self._get_connection() as conn:
            count = conn.execute("SELECT COUNT(*) FROM Users").fetchone()[0]
            if count == 0:
                users = [
                    ("Иванов Иван Иванович", "admin", self._hash_password("1234"), "admin", "—"),
                    ("Петрова Анна Сергеевна", "manager", self._hash_password("1234"), "manager", "—"),
                    ("Сидоров Алексей Петрович", "mech1", self._hash_password("1234"), "mechanic", "Моторист"),
                    ("Козлов Дмитрий Олегович", "mech2", self._hash_password("1234"), "mechanic", "Автоэлектрик"),
                ]
                conn.executemany(
                    "INSERT INTO Users (full_name, login, password_hash, role, specialization) VALUES (?, ?, ?, ?, ?)",
                    users
                )

                services = [
                    ("Замена масла и фильтра ДВС", 2500.0),
                    ("Компьютерная диагностика", 1500.0),
                    ("Замена передних тормозных колодок", 3200.0),
                    ("Регулировка развал-схождения", 2800.0),
                ]
                conn.executemany(
                    "INSERT INTO Services (service_name, price) VALUES (?, ?)",
                    services
                )

                clients = [
                    ("Смирнов", "Олег", "Викторович", "+79991112233"),
                    ("Волкова", "Елена", "Андреевна", "+79994445566"),
                ]
                conn.executemany(
                    "INSERT INTO Clients (last_name, first_name, patronymic, phone) VALUES (?, ?, ?, ?)",
                    clients
                )

                cars = [
                    (1, "Kia Rio", "А123ВС777", "Z94CB41BBER123456"),
                    (1, "Hyundai Solaris", "К555МН777", "Z94K241BBER987654"),
                    (2, "Toyota Camry", "О777ОО77", "JTNB11HK303065432"),
                ]
                conn.executemany(
                    "INSERT INTO Cars (client_id, brand_model, license_plate, vin) VALUES (?, ?, ?, ?)",
                    cars
                )

                conn.execute(
                    "INSERT INTO Orders (car_id, manager_id, appointment_datetime, status) VALUES (?, ?, ?, ?)",
                    (1, 2, "2026-12-14 10:00", "В работе")
                )
                conn.executemany(
                    "INSERT INTO Order_Services (order_id, service_id, mechanic_id, item_status) VALUES (?, ?, ?, ?)",
                    [
                        (1, 1, 3, "Выполнен"),
                        (1, 2, 4, "В работе"),
                    ]
                )

                conn.execute(
                    "INSERT INTO Orders (car_id, manager_id, appointment_datetime, status) VALUES (?, ?, ?, ?)",
                    (3, 2, "2026-12-15 14:00", "Ожидает")
                )
                conn.executemany(
                    "INSERT INTO Order_Services (order_id, service_id, mechanic_id, item_status) VALUES (?, ?, ?, ?)",
                    [
                        (2, 3, None, "Ожидает"),
                        (2, 4, None, "Ожидает"),
                    ]
                )

    def authenticate(self, login: str, password: str):
        pwd_hash = self._hash_password(password)
        with self._get_connection() as conn:
            return conn.execute(
                "SELECT * FROM Users WHERE login = ? AND password_hash = ?",
                (login, pwd_hash)
            ).fetchone()

    def get_all_users(self):
        with self._get_connection() as conn:
            return conn.execute("SELECT * FROM Users ORDER BY role, full_name").fetchall()

    def get_mechanics(self):
        with self._get_connection() as conn:
            return conn.execute(
                "SELECT * FROM Users WHERE role = 'mechanic' ORDER BY full_name"
            ).fetchall()

    def add_user(self, full_name: str, login: str, password: str, role: str, specialization: str = "—"):
        pwd_hash = self._hash_password(password)
        with self._get_connection() as conn:
            conn.execute(
                "INSERT INTO Users (full_name, login, password_hash, role, specialization) VALUES (?, ?, ?, ?, ?)",
                (full_name, login, pwd_hash, role, specialization or "—")
            )

    def delete_user(self, user_id: int):
        with self._get_connection() as conn:
            conn.execute("DELETE FROM Users WHERE user_id = ?", (user_id,))

    # --- КЛИЕНТЫ И АВТОМОБИЛИ ---
    def get_all_clients(self, last_name_filter: str = None):
        query = "SELECT * FROM Clients"
        params = ()
        if last_name_filter:
            query += " WHERE last_name LIKE ?"
            params = (f"{last_name_filter}%",)
        query += " ORDER BY last_name, first_name"
        with self._get_connection() as conn:
            return conn.execute(query, params).fetchall()

    def get_clients_with_cars(self, last_name_filter: str = None):
        query = """
            SELECT c.client_id, c.last_name, c.first_name, c.patronymic, c.phone,
                   TRIM(c.last_name || ' ' || c.first_name || ' ' || COALESCE(c.patronymic, '')) AS full_name,
                   car.car_id, car.brand_model, car.license_plate, car.vin
            FROM Clients c
            LEFT JOIN Cars car ON c.client_id = car.client_id
        """
        params = ()
        if last_name_filter:
            query += " WHERE c.last_name LIKE ?"
            params = (f"{last_name_filter}%",)
        query += " ORDER BY c.last_name, c.first_name, car.brand_model"
        with self._get_connection() as conn:
            return conn.execute(query, params).fetchall()

    def add_client(self, last_name: str, first_name: str, patronymic: str, phone: str):
        with self._get_connection() as conn:
            conn.execute(
                "INSERT INTO Clients (last_name, first_name, patronymic, phone) VALUES (?, ?, ?, ?)",
                (last_name, first_name, patronymic or "", phone)
            )

    def add_car(self, client_id: int, brand_model: str, license_plate: str, vin: str = None):
        with self._get_connection() as conn:
            conn.execute(
                "INSERT INTO Cars (client_id, brand_model, license_plate, vin) VALUES (?, ?, ?, ?)",
                (client_id, brand_model, license_plate, vin if vin else None)
            )

    def delete_client(self, client_id: int):
        with self._get_connection() as conn:
            conn.execute("DELETE FROM Clients WHERE client_id = ?", (client_id,))

    def delete_car(self, car_id: int):
        with self._get_connection() as conn:
            conn.execute("DELETE FROM Cars WHERE car_id = ?", (car_id,))

    # --- УСЛУГИ (ПРАЙС-ЛИСТ) ---
    def get_all_services(self):
        with self._get_connection() as conn:
            return conn.execute("SELECT * FROM Services ORDER BY service_name").fetchall()

    def add_service(self, service_name: str, price: float):
        with self._get_connection() as conn:
            conn.execute(
                "INSERT INTO Services (service_name, price) VALUES (?, ?)",
                (service_name, price)
            )

    def update_service(self, service_id: int, service_name: str, price: float):
        with self._get_connection() as conn:
            conn.execute(
                "UPDATE Services SET service_name = ?, price = ? WHERE service_id = ?",
                (service_name, price, service_id)
            )

    def delete_service(self, service_id: int):
        with self._get_connection() as conn:
            conn.execute("DELETE FROM Services WHERE service_id = ?", (service_id,))

    # --- ЗАКАЗ-НАРЯДЫ (НЕСКОЛЬКО УСЛУГ И МЕХАНИКОВ НА 1 АВТО) ---
    def _recalculate_order_status(self, conn, order_id: int):
        items = conn.execute(
            "SELECT item_status, mechanic_id FROM Order_Services WHERE order_id = ?",
            (order_id,)
        ).fetchall()
        if not items:
            return

        statuses = [row["item_status"] for row in items]
        if all(st == "Выполнен" for st in statuses):
            new_status = "Выполнен"
        elif any(st in ("В работе", "Выполнен") or row["mechanic_id"] is not None for st, row in zip(statuses, items)):
            new_status = "В работе"
        else:
            new_status = "Ожидает"

        conn.execute("UPDATE Orders SET status = ? WHERE order_id = ?", (new_status, order_id))

    def get_all_orders(self, date_filter: str = None):
        query = """
            SELECT 
                o.order_id, o.appointment_datetime, o.status,
                TRIM(c.last_name || ' ' || c.first_name || ' ' || COALESCE(c.patronymic, '')) AS client_name,
                c.phone AS client_phone,
                car.brand_model, car.license_plate, COALESCE(car.vin, 'Не указан') AS vin,
                m.full_name AS manager_name,
                COALESCE(SUM(s.price), 0) AS total_price,
                GROUP_CONCAT('• ' || s.service_name || ' (' || CAST(ROUND(s.price) AS INT) || ' ₽)', '\n') AS services_summary,
                GROUP_CONCAT('• ' || COALESCE(mech.full_name || ' (' || mech.specialization || ')', 'Не назначен') || ' [' || os.item_status || ']', '\n') AS mechanics_summary
            FROM Orders o
            JOIN Cars car ON o.car_id = car.car_id
            JOIN Clients c ON car.client_id = c.client_id
            JOIN Users m ON o.manager_id = m.user_id
            LEFT JOIN Order_Services os ON o.order_id = os.order_id
            LEFT JOIN Services s ON os.service_id = s.service_id
            LEFT JOIN Users mech ON os.mechanic_id = mech.user_id
        """
        params = ()
        if date_filter:
            query += " WHERE o.appointment_datetime LIKE ?"
            params = (f"{date_filter}%",)
        query += " GROUP BY o.order_id ORDER BY o.appointment_datetime DESC"

        with self._get_connection() as conn:
            return conn.execute(query, params).fetchall()

    def get_order_by_id(self, order_id: int):
        with self._get_connection() as conn:
            header = conn.execute("""
                SELECT 
                    o.order_id, o.appointment_datetime, o.status,
                    TRIM(c.last_name || ' ' || c.first_name || ' ' || COALESCE(c.patronymic, '')) AS client_name,
                    c.phone AS client_phone,
                    car.brand_model, car.license_plate, COALESCE(car.vin, 'Не указан') AS vin,
                    m.full_name AS manager_name
                FROM Orders o
                JOIN Cars car ON o.car_id = car.car_id
                JOIN Clients c ON car.client_id = c.client_id
                JOIN Users m ON o.manager_id = m.user_id
                WHERE o.order_id = ?
            """, (order_id,)).fetchone()

            if not header:
                return None

            items = conn.execute("""
                SELECT 
                    os.item_id, os.item_status,
                    s.service_name, s.price,
                    COALESCE(mech.full_name || ' (' || mech.specialization || ')', 'Не назначен') AS mechanic_info
                FROM Order_Services os
                JOIN Services s ON os.service_id = s.service_id
                LEFT JOIN Users mech ON os.mechanic_id = mech.user_id
                WHERE os.order_id = ?
                ORDER BY os.item_id ASC
            """, (order_id,)).fetchall()

            result = dict(header)
            result["items"] = [dict(i) for i in items]
            result["total_price"] = sum(i["price"] for i in result["items"])
            return result

    def add_order(self, car_id: int, manager_id: int, appointment_datetime: str, items: list):
        if not items:
            raise ValueError("Добавьте хотя бы одну услугу в заказ!")

        with self._get_connection() as conn:
            checked_mechs = set()
            for item in items:
                mech_id = item.get("mechanic_id")
                if mech_id and mech_id not in checked_mechs:
                    checked_mechs.add(mech_id)
                    busy = conn.execute("""
                        SELECT COUNT(*) 
                        FROM Order_Services os
                        JOIN Orders o ON os.order_id = o.order_id
                        WHERE os.mechanic_id = ? 
                          AND o.appointment_datetime = ? 
                          AND os.item_status != 'Отменен'
                    """, (mech_id, appointment_datetime)).fetchone()[0]
                    if busy > 0:
                        mech_name = conn.execute(
                            "SELECT full_name FROM Users WHERE user_id = ?", (mech_id,)
                        ).fetchone()["full_name"]
                        raise ValueError(f"Механик {mech_name} уже занят на это время!")

            has_assigned = any(i.get("mechanic_id") for i in items)
            order_status = "В работе" if has_assigned else "Ожидает"

            cur = conn.execute(
                """INSERT INTO Orders (car_id, manager_id, appointment_datetime, status) 
                   VALUES (?, ?, ?, ?)""",
                (car_id, manager_id, appointment_datetime, order_status)
            )
            order_id = cur.lastrowid

            for item in items:
                mech_id = item.get("mechanic_id")
                item_status = "В работе" if mech_id else "Ожидает"
                conn.execute(
                    """INSERT INTO Order_Services (order_id, service_id, mechanic_id, item_status) 
                       VALUES (?, ?, ?, ?)""",
                    (order_id, item["service_id"], mech_id, item_status)
                )

    def get_free_orders(self):
        with self._get_connection() as conn:
            return conn.execute("""
                SELECT os.item_id, o.order_id, o.appointment_datetime, 
                       car.brand_model, car.license_plate, 
                       s.service_name, s.price
                FROM Order_Services os
                JOIN Orders o ON os.order_id = o.order_id
                JOIN Cars car ON o.car_id = car.car_id
                JOIN Services s ON os.service_id = s.service_id
                WHERE os.mechanic_id IS NULL AND os.item_status = 'Ожидает'
                ORDER BY o.appointment_datetime ASC, os.item_id ASC
            """).fetchall()

    def get_mechanic_orders(self, mechanic_id: int):
        with self._get_connection() as conn:
            return conn.execute("""
                SELECT os.item_id, o.order_id, o.appointment_datetime, os.item_status,
                       car.brand_model, car.license_plate, 
                       s.service_name, s.price
                FROM Order_Services os
                JOIN Orders o ON os.order_id = o.order_id
                JOIN Cars car ON o.car_id = car.car_id
                JOIN Services s ON os.service_id = s.service_id
                WHERE os.mechanic_id = ?
                ORDER BY o.appointment_datetime ASC, os.item_id ASC
            """, (mechanic_id,)).fetchall()

    def assign_mechanic(self, item_id: int, mechanic_id: int) -> bool:
        with self._get_connection() as conn:
            row = conn.execute("SELECT order_id FROM Order_Services WHERE item_id = ?", (item_id,)).fetchone()
            if not row:
                return False
            cursor = conn.execute(
                """UPDATE Order_Services 
                   SET mechanic_id = ?, item_status = 'В работе' 
                   WHERE item_id = ? AND mechanic_id IS NULL AND item_status = 'Ожидает'""",
                (mechanic_id, item_id)
            )
            if cursor.rowcount > 0:
                self._recalculate_order_status(conn, row["order_id"])
                return True
            return False

    def complete_order_item(self, item_id: int):
        with self._get_connection() as conn:
            row = conn.execute("SELECT order_id FROM Order_Services WHERE item_id = ?", (item_id,)).fetchone()
            if row:
                conn.execute("UPDATE Order_Services SET item_status = 'Выполнен' WHERE item_id = ?", (item_id,))
                self._recalculate_order_status(conn, row["order_id"])

    def update_order_status(self, order_id: int, status: str):
        with self._get_connection() as conn:
            conn.execute("UPDATE Orders SET status = ? WHERE order_id = ?", (status, order_id))
            if status == "Выполнен":
                conn.execute("UPDATE Order_Services SET item_status = 'Выполнен' WHERE order_id = ?", (order_id,))

    def delete_order(self, order_id: int):
        with self._get_connection() as conn:
            conn.execute("DELETE FROM Orders WHERE order_id = ?", (order_id,))

    def get_statistics(self):
        with self._get_connection() as conn:
            row = conn.execute("""
                SELECT 
                    COUNT(DISTINCT o.order_id) AS total_completed,
                    COALESCE(ROUND(AVG(order_totals.total), 2), 0) AS avg_price,
                    COALESCE(MIN(order_totals.total), 0) AS min_price,
                    COALESCE(MAX(order_totals.total), 0) AS max_price
                FROM Orders o
                JOIN (
                    SELECT os.order_id, SUM(s.price) AS total
                    FROM Order_Services os
                    JOIN Services s ON os.service_id = s.service_id
                    GROUP BY os.order_id
                ) order_totals ON o.order_id = order_totals.order_id
                WHERE o.status = 'Выполнен'
            """).fetchone()
            return dict(row)
